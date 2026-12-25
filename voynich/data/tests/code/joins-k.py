"""At words ending in n or y, compare the next k inside and across lines.

    python tools/joins-k.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import numpy as np
import grid

carry=importlib.import_module("joins-carry")
distribution=carry.chance.distribution
readers=importlib.import_module("labels-readers")


def pages():
    original=defaultdict(list)
    for r in grid.read_voynich():
        if r["unit"]=="P" and not r["sequence"] and r["section"]=="H" and r["hand"]=="1":
            original[r["page"]].append(r)
    rows=[r for v in original.values() for r in v]
    copies=[{r["locus"]:grid.words_of(r["body"],False) for r in lines
             if r["unit"]=="P" and not r["sequence"]} for lines in
            [rows,*[readers.read(f,set(original)) for f in ("IT2a-n.txt","RF1b-e.txt")]]]
    for name,copy in zip(("ZL","Takahashi","RF"),copies):
        for restrict in (False,True):
            result={}
            for page,lines in original.items():
                inside,cross=[],[]
                prev=[]
                for i,line in enumerate(lines):
                    ws=copy.get(line["locus"],[])
                    inside.extend((a[-1],b[0]) for a,b in zip(ws,ws[1:]) if a[-1] in "ny")
                    if prev and ws and prev[-1][-1] in "ny":
                        if not restrict or not (lines[i-1]["end"] or line["start"]):
                            cross.append((prev[-1][-1],ws[0][0]))
                    prev=ws
                result[page]=inside,cross
            yield name,restrict,result


def score(pairs,change=1,rng=None):
    counts=np.zeros(4,dtype=int)
    dist=np.ones(1)
    moves=0
    for inside,cross in pairs.values():
        a,b=[distribution(t,("n","k")) for t in (inside,cross)]
        n,m=inside.count(("n","k")),cross.count(("n","k"))
        x,y=n+inside.count(("y","k")),m+cross.count(("y","k"))
        if rng is not None:
            # Put k in random places among the n and y endings on this page.
            # Reduce the odds after n tenfold inside. At breaks, keep or drop it.
            def draw(d,odds):
                w=d*odds**np.arange(len(d))
                return int(rng.choice(len(w),p=w/sum(w)))
            n,m=draw(a,.1),draw(b,change)
        counts+=[n,x-n,m,y-m]
        d=carry.split(a,b,n+m)
        moves+=np.count_nonzero(d)>1
        dist=np.convolve(dist,d)
    return [*counts,moves,round(dist@np.arange(len(dist)),3),round(100*sum(dist[counts[2]:]),5)]


def main():
    rng=np.random.default_rng(244)
    rows=[]
    for name,restrict,data in pages():
        row=score(data)
        if name=="ZL" and not restrict:
            assert list(row[:4])==[7,140,10,8]
        rows.append([name,"Within paragraphs" if restrict else "All breaks",*row])
        if name=="ZL":
            for label,change in [("Keep going",.1),("Start over",1.)]:
                trials=np.array([score(data,change,rng) for _ in range(500)])
                print(label,restrict,"below five",sum(trials[:,-1]<=5),"of 500")
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/joins-k.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy where nk yk n y pages expect chance".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
