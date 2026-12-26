"""Check estimated space against the widths of other words on each line.

    python tools/room-other-words.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

clear=importlib.import_module("room-clearance")
N=2000


def estimates(lines,boxes,a,b):
    widths=defaultdict(list)
    sizes=defaultdict(list)
    margins=[]
    units=[]
    gaps=[]
    for l,row in lines.items():
        if l in (a,b):
            continue
        prev=None
        for j,w in enumerate(row,1):
            v=boxes.get((l,j))
            if not v or w!=v[0] or not w:
                prev=None
                continue
            _,x,y,_=v
            n=len(grid.eva_signs(w))
            if prev is not None and prev<=x:
                gaps.append(x-prev)
            prev=y
            if j==len(row):
                margins.append(y)
            widths[w].append(y-x)
            sizes[n].append(y-x)
            units.append((y-x)/n)
    if len(margins)<5 or not gaps:
        return
    margin=np.percentile(margins,90)
    gap=np.median(gaps)
    unit=np.median(units)
    def predict(w):
        n=len(grid.eva_signs(w))
        if w in widths:
            return np.median(widths[w])
        if n in sizes:
            return np.median(sizes[n])
        return n*unit
    result=[]
    for l in (a,b):
        first=boxes.get((l,1))
        if not first or first[0]!=lines[l][0] or margin<=first[1]:
            return
        total=sum(predict(w) for w in lines[l])+gap*(len(lines[l])-1)
        use=[]
        prev=None
        large=False
        for j,w in enumerate(lines[l],1):
            v=boxes.get((l,j))
            if not v or w!=v[0]:
                prev=None
                continue
            if prev is not None and v[1]-prev>2*unit:
                large=True
            prev=v[2]
            if 1<j<len(lines[l]) and w:
                use.append((w,(l,j),np.log((v[2]-v[1])/predict(w))))
        result.append((np.log((margin-first[1])/total),use,large))
    return result


def sample():
    lines=defaultdict(dict)
    valid={p for p,v in clear.strips.dots.pages().items() if v[1]}
    boxes=clear.strips.dots.boxes.boxes(valid)
    for r in grid.read_voynich():
        if r["page"] in valid and r["unit"]=="P" and not r["sequence"]:
            lines[r["page"]][r["locus"]]=grid.words_of(r["body"],False)
    for p,s,old,groups in clear.sample():
        cache={}
        def estimate(a,b):
            if (a,b) not in cache:
                cache[a,b]=estimates(lines[p],boxes[p],a,b)
            return cache[a,b]
        yield p,s,groups,estimate


def compare(word,g,estimate,noise,rng):
    def neighbors(use):
        other=[(k,r) for w,k,r in use if w!=word]
        if len(other)<3:
            return
        for k,r in other:
            if k not in noise:
                noise[k]=rng.normal(0,.05,N)
        return np.median([r for k,r in other]),np.median([noise[k] for k,r in other],axis=0)
    def score(x):
        return (x>1e-9)+.5*(abs(x)<=1e-9)
    data=defaultdict(list)
    for u in g:
        for v in g:
            if u[1]!=2 or v[1]!=0 or u[0]==v[0]:
                continue
            pred=estimate(u[0],v[0])
            if pred is None:
                continue
            (a,p,s),(b,q,t)=pred
            d=a-b
            if abs(d)<1e-9:
                continue
            x,y=neighbors(p),neighbors(q)
            if x is None or y is None:
                continue
            sign=np.sign(d)
            target=score(sign*np.log(u[5]/v[5]))
            nearby=score(sign*(x[0]-y[0]))
            random=sign*(x[1]-y[1])
            row=np.r_[target,nearby,score(0.),score(abs(d)),score(random),score(random+abs(d))]
            data["All"].append(row)
            data["Large gap" if s or t else "No large gap"].append(row)
            data["More below" if d>0 else "Less below"].append(row)
            if abs(d)>np.log(1.1):
                data["Over 10%"].append(row)
    for k,rows in data.items():
        yield k,len(rows),np.mean(rows,axis=0)


def main():
    rng=np.random.default_rng(450)
    scores=defaultdict(lambda:defaultdict(list))
    pairs=defaultdict(int)
    counts=defaultdict(int)
    for p,s,groups,estimate in sample():
        noise={}
        page=defaultdict(list)
        for word,g in groups.items():
            for k,n,v in compare(word,g,estimate,noise,rng):
                page[k].append(v)
                pairs[k]+=n
                counts[k]+=1
        for k,v in page.items():
            scores[k][s].append(np.mean(v,axis=0))
    rows=[]
    for k,sheets in scores.items():
        values=np.mean([np.mean(v,axis=0) for v in sheets.values()],axis=0)
        for model,exact,d in zip(("Space","Fit"),values[2:4],values[4:].reshape(2,N)):
            row=[k,model,len(sheets),sum(map(len,sheets.values())),counts[k],pairs[k],
                 *values[:2],exact,*np.quantile(d,[.025,.5,.975]),N,
                 sum(d>=values[1]-1e-9),sum(d<=values[1]+1e-9)]
            rows.append([round(float(x),6) if isinstance(x,float) else x for x in row])
            print(*rows[-1])
    with (grid.ROOT/"meaning/room-other-words.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("rule model sheets pages types pairs target other exact low mid high tries above below".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
