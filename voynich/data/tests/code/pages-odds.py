"""Count the chance of reaching fifty words when trading whole lines.

    python tools/pages-odds.py sources/corpora
"""
from collections import Counter
from math import comb,sqrt
import csv
import grid
import importlib

src=importlib.import_module("pages-fit")


def totals(lines,k):
    counts=[Counter() for _ in range(k+1)]
    counts[0][0]=1
    for h in lines:
        for j in range(k,0,-1):
            for s,n in counts[j-1].items():
                counts[j][s+h]+=n
    assert sum(counts[k].values())==comb(len(lines),k)
    return counts[k]


def count(data,p,rule,other,marks):
    need=Counter(b if rule=="Width" else 0 for b,w in data[p])
    possible=Counter({0:1})
    forced=0
    for bucket,k in need.items():
        pool=[(q,6 if marks else len(w)) for q in data for b,w in data[q]
              if (rule=="Free" or b==bucket) and (not other or q!=p)]
        forced+=max(0,k-sum(q!=p for q,h in pool))
        choices=totals([h for q,h in pool],k)
        nxt=Counter()
        for s,a in possible.items():
            for t,b in choices.items():
                nxt[s+t]+=a*b
        possible=nxt
    if not possible:
        assert other and forced
        return [forced,0,0]+["-"]*5
    allways=sum(possible.values())
    high=sum(v for k,v in possible.items() if k>=50)
    mean=sum(k*v for k,v in possible.items())/allways
    sd=sqrt(sum((k-mean)**2*v for k,v in possible.items())/allways)
    if marks:
        assert set(possible)=={6*len(data[p])} and high==allways*int(6*len(data[p])>=50)
    return [forced,allways,high,min(possible),max(possible),mean,sd,high/allways]

def rows():
    trials=list(grid.read_tsv(grid.ROOT/"meaning/pages-cutoff.tsv"))
    meta,words=src.src.src.sample()
    for group,watch in [("B",{"f10v":"ten","f11r":"eleven"}),("G",{"f52r":"fiftytwo","f53r":"fiftythree"})]:
        key=("1","A","H",group)
        data=src.load({p for p in meta if meta[p][:-1]==key})
        for p,field in watch.items():
            for rule in ("Free","Width"):
                record,=[r for r in trials if r["group"]==" ".join(key) and r["missing"]=="Trade"
                         and r["bins"]==("0" if rule=="Free" else "10")]
                for other in (False,True):
                    for marks in (False,True):
                        measured=1-int(record[field])/int(record["tries"]) if not other and not marks else "-"
                        yield [p,rule,"Other" if other else "All","Six" if marks else "Real",
                               *count(data,p,rule,other,marks),measured]


def main():
    with (grid.ROOT/"meaning/pages-odds.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page rule pool counts forced ways enough low high mean sd chance sample".split())
        for row in rows():
            values=[round(v,8) if isinstance(v,float) else v for v in row]
            w.writerow(values)
            if row[3]=="Real":
                print(*values)


if __name__=="__main__":
    main()
