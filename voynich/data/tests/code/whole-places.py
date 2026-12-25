"""Find aligned six-sign repeats made of the same words in the same positions.

    python tools/whole-places.py sources/corpora
"""
from collections import defaultdict,Counter
import csv
import importlib
import grid

maker=importlib.import_module("maker-lines")
readers=importlib.import_module("labels-readers")


def prepare(r):
    words=grid.words_of(r["body"],False)
    signs=maker.edge.signs(r)
    pos=[(i,t) for i,w in enumerate(words) for t in range(len(maker.edge.signs({"body":w})))]
    assert len(pos)==len(signs)
    return words,signs,pos


def compare(r,s):
    a,x,ids=prepare(r)
    b,y,jds=prepare(s)
    for i in range(1,len(x)-6):
        for j in range(max(1,i-1),min(len(y)-6,i+2)):
            if x[i:i+6]!=y[j:j+6] or "?" in x[i:i+6]:
                continue
            if min(i,j)>1 and x[i-1]==y[j-1] and x[i-1]!="?":
                continue
            pairs=[]
            for step in range(6):
                u,w=ids[i+step]
                v,z=jds[j+step]
                if a[u]!=b[v] or w!=z:
                    break
                pairs.append((u,v))
            else:
                yield i,j,pairs[0][0],pairs[0][1]," ".join(a[pairs[0][0]:pairs[-1][0]+1])


def main():
    use,actual=maker.working()
    raw=defaultdict(list)
    for r in grid.read_voynich():
        if r["page"] in use and r["unit"]=="P" and not r["sequence"] and maker.edge.signs(r):
            raw[r["page"]].append(r)
    others=[{r["locus"]:r for r in readers.read(f,set(use)) if r["unit"]=="P" and not r["sequence"]}
            for f in ("IT2a-n.txt","RF1b-e.txt")]
    rows=[]
    for p,lines in sorted(raw.items()):
        for a,b in zip(lines,lines[1:]):
            k,l=a["locus"],b["locus"]
            def seen(d,w):
                return "Yes" if k in d and l in d and any(x[-1]==w for x in compare(d[k],d[l])) else "No"
            for i,j,u,v,w in compare(a,b):
                rows.append([use[p],k,u+1,l,v+1,i+1,j+1,w,*[seen(d,w) for d in others]])
    for style in "AB":
        stats=maker.measure("",style,[actual[k] for k in use if use[k]==style])
        print(style,stats[5],Counter((" " in r[7],r[-2],r[-1]) for r in rows if r[0]==style))
    print(*rows[:4],sep="\n")
    with (grid.ROOT/"meaning/whole-places.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("style upper u lower v first second words it rf".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
