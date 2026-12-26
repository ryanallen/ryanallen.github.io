"""Let each artificial book choose its least connected folded sheet."""
import csv
from statistics import mean
from collections import defaultdict
import grid


def rows():
    books = defaultdict(dict)
    with (grid.ROOT/"meaning/plant-star-baths.tsv").open(encoding="utf8") as f:
        for r in csv.DictReader(f,delimiter="\t"):
            books[r["source"],int(r["run"])][r["sheet"],r["bath"]] = r
    for (src,num),d in books.items():
        targets = sorted({p for p,q in d})
        refs = sorted({q for p,q in d if q!="All"})
        def rate(p,q,key):
            r = d[p,q]
            return 100*int(r["possible"])/int(r[key])
        for key in ("eligible","familiar"):
            gaps = {p:mean(rate(s,"All",key) for s in targets if s!=p)-rate(p,"All",key) for p in targets}
            choice = max(targets,key=gaps.get) if num else "T2"
            wins = sum(all(rate(s,q,key)>rate(choice,q,key) for s in targets if s!=choice) for q in refs)
            yield [src,num,key,choice,round(rate(choice,"All",key),5),round(gaps[choice],5),wins]


if __name__=="__main__":
    data = list(rows())
    full = []
    for r in data:
        group = [q for q in data if q[1] and q[2]==r[2]]
        full.append([*r,sum(q[5]>=r[5] for q in group),sum(q[6]>=r[6] and q[5]>=r[5] for q in group)])
    with (grid.ROOT/"meaning/plant-star-bath-choice.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run unit sheet rate gap wins high joint".split())
        wr.writerows(full)
    for r in full[:6]:
        print(*r)
