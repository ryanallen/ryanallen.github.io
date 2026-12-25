"""Does the same word come before labels on several pages?

    python tools/labels-beside.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import random
from statistics import mean
import grid

readers = importlib.import_module("labels-readers")
near = readers.near
herbal = importlib.import_module("herba-pairs")


def samples():
    groups,body,tags = near.sample()
    keep = {p:tags[p]&set(body[p]) for pages in groups.values() for p in pages if tags[p]&set(body[p])}
    orig = grid.read_voynich()
    names,_ = readers.index(orig)
    for label,lines in [("Zandbergen and Landini",orig),
                        ("Takahashi",list(readers.read("IT2a-n.txt",set(keep)))),
                        ("Reference",list(readers.read("RF1b-e.txt",set(keep))))]:
        other,words = readers.index(lines)
        labels = {p:{w for k,w in names[p].items()
                     if w in keep[p] and other[p].get(k)==w and w in words[p]} for p in keep}
        rows = [(r["page"],grid.words_of(r["body"],False))
                for r in lines if r["page"] in keep and not r["sequence"] and r["unit"]=="P"]
        yield label,rows,labels
    bodies = herbal.bodies()
    tags = {n:{name[0]} for n,name,_ in herbal.herb.chapters()
            if len(name)==1 and name[0] in bodies[n]}
    yield "Latin herbal",[(p,bodies[p]) for p in tags],tags


def size(graph):
    # Find the largest set using each page and each label at most once.
    assigned = {}
    def take(page,seen):
        for word in sorted(graph[page]):
            if word in seen:
                continue
            seen.add(word)
            if word not in assigned or take(assigned[word],seen):
                assigned[word] = page
                return True
        return False
    return sum(take(p,set()) for p in graph)


def best(rows,labels,delta):
    seen = defaultdict(lambda:defaultdict(set))
    for p,line in rows:
        for j,w in enumerate(line):
            k = j+delta
            if w in labels[p] and 0<=k<len(line) and line[k].isalpha():
                seen[line[k]][p].add(w)
    scores = {w:size(g) for w,g in seen.items()}
    most = max(scores.values(),default=0)
    return most,sorted(w for w,n in scores.items() if n==most)


def main():
    assert size({1:{"x","y"},2:{"x"},3:{"y"}})==2
    assert size({1:{"x","z"},2:{"x","y"},3:{"x"}})==3
    rng = random.Random(228)
    out = []
    for name,rows,labels in samples():
        for delta,side in ((-1,"Before"),(1,"After")):
            for add in (False,True):
                if add and name!="Zandbergen and Landini":
                    continue
                if add:
                    target = []
                    for p,line in rows:
                        a = rng.sample(line,len(line))
                        fake = []
                        for w in a:
                            if w in labels[p] and delta<0:
                                fake.append("example")
                            fake.append(w)
                            if w in labels[p] and delta>0:
                                fake.append("example")
                        target.append((p,fake))
                else:
                    target = rows
                obs,top = best(target,labels,delta)
                scores = [best([(p,rng.sample(line,len(line))) for p,line in target],labels,delta)[0]
                          for _ in range(2000)]
                print(name,side,add,obs,top)
                out.append(["Fixed word in nonsense" if add else name,side,sum(map(len,labels.values())),
                            obs,len(top),", ".join(top) if len(top)<=4 else "Several",
                            f"{mean(scores):.3f}",sum(x>=obs for x in scores)])
    print(*out,sep="\n")
    with (grid.ROOT/"meaning/labels-beside.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book side labels most ties word average high".split())
        w.writerows(out)


if __name__=="__main__":
    main()
