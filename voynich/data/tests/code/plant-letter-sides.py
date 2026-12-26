"""Compare letter rates on each side of a leaf and across a fold."""
from collections import Counter,defaultdict
from functools import lru_cache
import csv
import importlib
from statistics import mean,pstdev
import numpy as np
import grid

trial = importlib.import_module("plant-favorites-here")
edge = trial.edge


@lru_cache(None)
def size(w):
    return len(grid.currier_signs(w))


def cases():
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    lines = {l:(p[0],n,ps,pe) for p,ls in zip(t["pages"],t["lines"]) if p[0] in labels for n,ps,pe,_,l in ls}
    def pack(text):
        data = defaultdict(list)
        for l,(p,n,ps,pe) in lines.items():
            words = text.get(l,[])
            for i,v in enumerate(words):
                if v.isalpha():
                    data[p].append((v,(size(v),i==0,i==len(words)-1,ps,pe)))
        assert len(data)==76
        return data
    def by_line(values):
        return {l:[values.get((p,l,i),"?") for i in range(n)] for l,(p,n,_,_) in lines.items()}
    for src,space,text in edge.made.sites.readings.copies(set(lines)):
        if space=="Closed":
            if src=="ZL":
                assert pack(text)==pack(by_line(w))
            yield src,0,pack(text),names
    for seed in range(807000,807800,100):
        for rule in ("Usual","Both"):
            raw = edge.warm.generate(t,seed,rule,w,trial.code)
            yield rule,seed,pack(by_line(raw)),names


def measures(data,names,letters):
    keys = [(c,k) for c in letters for k in ("Any","End","Other")]
    def flags(w):
        return np.array([c in w if k=="Any" else w.endswith(c) if k=="End" else
                         c in w and not w.endswith(c) for c,k in keys],float)
    totals,by,observed = {},{},{}
    groups = defaultdict(list)
    for p,ws in data.items():
        s = names[p]
        groups[s].append(p)
        observed[p] = np.zeros(len(keys))
        for w,slot in ws:
            hit = flags(w)
            observed[p] += hit
            for n in (5,3,1,0):
                field = slot[:n]
                for d,k in [(totals,field),(by,(s,field))]:
                    if k not in d:
                        d[k] = [0,np.zeros(len(keys))]
                    d[k][0] += 1
                    d[k][1] += hit
    expected = {}
    for p,ws in data.items():
        x = np.zeros(len(keys))
        for _,slot in ws:
            for n in (5,3,1,0):
                field = slot[:n]
                m,a = totals[field]
                j,b = by[names[p],field]
                if m-j>=10:
                    x += (a-b)/(m-j)
                    break
        expected[p] = 100*x/len(ws)
        observed[p] *= 100/len(ws)
    for rule in ("All","Left"):
        vals = {p:observed[p]-(0 if rule=="All" else expected[p]) for p in data}
        folded,sides = [],[]
        for ps in groups.values():
            if len(ps)==4:
                a,b,c,d = ps
                assert a[:-1]==b[:-1] and c[:-1]==d[:-1] and a[:-1]!=c[:-1]
                folded.append(abs((vals[a]+vals[b]-vals[c]-vals[d])/2))
                sides.extend([abs(vals[a]-vals[b]),abs(vals[c]-vals[d])])
        assert len(folded)==16
        u = np.stack(list(vals.values()))
        stats = [u.mean(axis=0),u.std(axis=0),np.mean(folded,axis=0),np.mean(sides,axis=0)]
        for i,(c,k) in enumerate(keys):
            yield [rule,c,k,*[round(v[i],6) for v in stats]]


def rows():
    letters = "acdehiklnoqrsty"
    for src,seed,data,names in cases():
        for r in measures(data,names,letters):
            yield [src,seed,*r]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-sides.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial rule letter part rate spread fold sides".split())
        wr.writerows(data)
    for r in data:
        if not r[1] and r[3]=="y" and (r[0]=="ZL" or r[2]=="Left"):
            sims = [t for t in data if t[1] and t[2:5]==r[2:5]]
            print(*r,*[round(mean(t[i] for t in sims),3) for i in range(5,9)],
                  *[sum(t[i]>=r[i] for t in sims) for i in range(6,9)])
    for rule in ("All","Left"):
        for part in ("Any","End","Other"):
            gaps = {}
            for c in "acdehiklnoqrsty":
                rs = [r for r in data if r[2:5]==[rule,c,part]]
                gaps[c] = mean(r[6] for r in rs if not r[1])-mean(r[6] for r in rs if r[1])
            print(rule,part,sorted(gaps,key=gaps.get,reverse=True)[:4])
