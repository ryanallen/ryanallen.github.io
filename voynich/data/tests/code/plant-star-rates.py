"""Use the same target and source comparisons with both denominators."""
import csv
from collections import defaultdict
from statistics import mean
import grid


def rows():
    scores = defaultdict(dict)
    with (grid.ROOT/"meaning/plant-star-chances.tsv").open(encoding="utf8") as f:
        for r in csv.DictReader(f,delimiter="\t"):
            n,m,h,e = (float(r[k]) for k in ("lines","chances","hits","expected"))
            for name,value in (("Chance",m/n),("All",h/n),("Possible",h/m),
                               ("Extra all",(h-e)/n),("Extra possible",(h-e)/m)):
                scores[name,r["source"],int(r["run"])][r["sheet"]] = 100*value
    deficits = {}
    for key,vals in scores.items():
        assert len(vals)==4
        deficits[key] = {k:mean(v for i,v in vals.items() if i!=k)-z for k,z in vals.items()}
    for (kind,src,num),vals in scores.items():
        other = [max(d.values()) for (k,s,n),d in deficits.items() if k==kind and n]
        assert len(other)==32
        for sheet,val in vals.items():
            gap = deficits[kind,src,num][sheet]
            yield [src,num,sheet,kind,round(val,5),1+sum(v<val for v in vals.values()),round(gap,5),
                   sum(v>=gap for v in other)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-rates.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run sheet score rate rank gap fake".split())
        wr.writerows(data)
    for r in data:
        if not r[1] and r[2]=="T2":
            print(*r)
