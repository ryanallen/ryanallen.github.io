"""Estimate line and page counts using other leaves in the same hand.

    python tools/pages-estimate.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np

src=importlib.import_module("pages-fit")
targets=["f10v","f11r","f52r","f53r"]


def data():
    meta,ws=src.src.src.sample()
    keys={meta[p[0]][:-1] for _,g,p,_ in src.src.sample() if g=="H"}
    lines=src.load({p for p in meta if meta[p][:-1] in keys})
    result=defaultdict(list)
    for p,rows in lines.items():
        for b,w in rows:
            result[meta[p][:2]].append((p,b,len(w)))
    return result


def estimates(group,rng):
    page,bins,counts=map(np.array,zip(*group))
    leaf=np.array([p[:-1] for p in page])
    values=np.stack((counts,np.full_like(bins,6),np.where(bins<0,6,bins+1),rng.permutation(counts)))
    for p in sorted(set(page)):
        test=page==p
        train=leaf!=p[:-1]
        assert train.any()
        allmean=values[:,train].mean(axis=1)
        use=sorted(set(bins[train])-{-1})
        pred=[]
        for b in bins[test]:
            if b<0 or not use:
                pred.append(allmean)
            else:
                nearest=min(use,key=lambda k:abs(k-b))
                pred.append(values[:,train&(bins==nearest)].mean(axis=1))
        pred=np.array(pred).T
        for j,name in enumerate(("Book","Equal","Proportional","Mixed")):
            actual=values[j,test]
            yield [name,p,len(actual),sum(bins[test]<0),actual.sum(),allmean[j]*len(actual),
                   pred[j].sum(),abs(allmean[j]-actual).mean(),abs(pred[j]-actual).mean()]

def rows():
    rng=np.random.default_rng(495)
    groups=data()
    allrows=[r for k in sorted(groups) for r in estimates(groups[k],rng)]
    for r in allrows:
        yield r+[abs(r[4]-r[5]),abs(r[4]-r[6])]
    for name in ("Book","Equal","Proportional","Mixed"):
        for group in ("All","Four","Other leaves"):
            sub=[r for r in allrows if r[0]==name and (group=="All" or group=="Four" and r[1] in targets
                 or group=="Other leaves" and r[1][:-1] not in {p[:-1] for p in targets})]
            weights=np.array([r[2] for r in sub])
            line=[np.average([r[j] for r in sub],weights=weights) for j in (7,8)]
            err=[np.mean([abs(r[4]-r[j]) for r in sub]) for j in (5,6)]
            yield [name,group,weights.sum(),sum(r[3] for r in sub),"-","-","-",*line,*err]


def main():
    with (grid.ROOT/"meaning/pages-estimate.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("set page lines bad words simple span plain fit total width".split())
        count=0
        for r in rows():
            vals=[round(float(v),5) if isinstance(v,float) else v for v in r]
            w.writerow(vals)
            count+=1
            if r[1]=="All" or (r[0]=="Book" and r[1] in targets+["Four","Other leaves"]):
                print(*vals)
        print(count)


if __name__=="__main__":
    main()
