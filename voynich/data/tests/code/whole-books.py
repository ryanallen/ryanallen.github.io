"""Compare individual fake books with the single-word matches in the B writing.

    python tools/whole-books.py sources/corpora SCRATCH

Use maker-overlap.py's records and maker-whole.py's single-word counts.
"""
import csv
import importlib
import json
from pathlib import Path
import sys
import grid

over=importlib.import_module("maker-overlap")


def inspect(k,lines):
    prev=None
    hits=first=0
    for locus,words,_ in lines:
        b,ids=over.line(k,locus,words)
        if not b:
            continue
        if prev:
            a,old,upper=prev
            for x,y in over.matches(a,b):
                if abs(x-y)>1:
                    continue
                u,i=old[x]
                v,j=ids[y]
                if i==j and upper[u]==words[v] and old[x+5][0]==u and ids[y+5][0]==v:
                    hits+=1
                    first+=u==v==0
        prev=b,ids,words
    return hits,first


def main():
    folder=Path(sys.argv[2]).resolve()
    data=[r for r in grid.read_tsv(grid.ROOT/"meaning/whole-places.tsv")
          if r["style"]=="B" and " " not in r["words"]]
    n=len(data)
    m=n-sum(r["u"]==r["v"]=="1" for r in data)
    out=[]
    scores=[r for r in grid.read_tsv(grid.ROOT/"meaning/maker-whole.tsv") if r["kind"]=="One word"]
    for j,r in enumerate(scores):
        path=folder/f"overlap-{r['seed']}-{j%4}.txt.json"
        raw=json.loads(path.read_text(encoding="utf8"))
        allrows,first=map(sum,zip(*(inspect(k,lines) for k,lines in raw["organ"])))
        assert allrows==int(r["matches"])
        out.append([r["version"],r["seed"],allrows,first,allrows-first])
    print(n,m)
    for name in over.pair.options:
        part=[r for r in out if r[0]==name]
        print(name,[(min(r[j] for r in part),max(r[j] for r in part),sum(r[j]>=t for r in part))
              for j,t in [(2,n),(4,m)]])
    with (grid.ROOT/"meaning/whole-books.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("writer seed matches first rest".split())
        w.writerows(out)


if __name__=="__main__":
    main()
