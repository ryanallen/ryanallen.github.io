"""Show how the largest letter difference depends on each plant bundle."""
from collections import Counter, defaultdict
from statistics import mean
import csv
import importlib
import grid

prior = importlib.import_module("plant-favorites-order")


def rows():
    for src,seed,pages,names in prior.inputs():
        sets = defaultdict(list)
        for p,ws in pages.items():
            sets[names[p]].extend(ws)
            sets[names[p][0]].extend(ws)
        n = sum(map(len,pages.values()))
        freq = Counter(c for ws in pages.values() for w in ws for c in set(w))
        letters = sorted(c for c,v in freq.items() if .05*n<=v<=.95*n)
        values = {c:{k:100*sum(c in w for w in ws)/len(ws) for k,ws in sets.items()} for c in letters}
        def gap(c,left="ABCD",right="FGOQ"):
            return mean(values[c][k] for k in right)-mean(values[c][k] for k in left)
        c = max(letters,key=lambda c:abs(gap(c)))
        sign = 1 if gap(c)>0 else -1
        for k in sorted(sets):
            yield [src,seed,c,k,len(sets[k]),sum(c in w for w in sets[k]),round(values[c][k],5),
                   round(gap(c),5),round(gap(c,"ABCD".replace(k,""),"FGOQ".replace(k,""))*sign,5),
                   round(gap(c,"BCD","FG")*sign,5)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-sheets.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial letter unit words hits share change omit middle".split())
        wr.writerows(data)
    one = {}
    for r in data:
        key = tuple(r[:2])
        if key not in one or r[8]<one[key][8]:
            one[key] = r
        if r[0]=="ZL":
            print(r[3],r[4],r[5],r[6],r[8])
    for r in list(one.values())[:3]:
        print(*r,*(sum(t[1]>0 and t[i]>=r[i] for t in one.values()) for i in (8,9)))
