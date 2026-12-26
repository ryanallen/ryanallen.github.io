"""Does a long-distance difference survive balancing sheets?

    python tools/room-balance.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np
from collections import defaultdict
from itertools import combinations

dist=importlib.import_module("room-distance")


def page(rows,rng):
    for kind,nums,a,b in dist.sides(dist.raw.convert(rows,"Original"),rng):
        a,b=a[:,:dist.N+1],b[:,:dist.N+1]
        x=(nums-nums.mean())/np.ptp(nums)
        change=(x[:,None]*(a+b)/2).sum(axis=0)/(x@x)
        yield kind,"Top to bottom",len(nums),change
        parts=defaultdict(list)
        for i,j in combinations(range(len(nums)),2):
            d=abs(nums[j]-nums[i])
            gap="Next" if d==1 else "Two to five" if d<=5 else "Six or more"
            parts[gap].append((i,j))
        for gap,pairs in parts.items():
            i,j=np.array(pairs).T
            numerator=((a[i]-a[j])*(b[i]-b[j])).sum(axis=0)
            denom=np.sqrt(((a[i]**2+a[j]**2).sum(axis=0))*((b[i]**2+b[j]**2).sum(axis=0)))
            if np.all(denom>0):
                yield kind,gap,len(pairs),numerator/denom


def main():
    rng=np.random.default_rng(412)
    groups=defaultdict(list)
    meta={r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    detail=[]
    for src,p,rows in dist.raw.source():
        for kind,gap,n,v in page(rows,rng):
            groups[kind,gap].append((meta[p],p,n,v))
            detail.append([kind,gap,"Page",1,1,n,int(v[0]>0),v[0],*np.quantile(v[1:],[.025,.5,.975]),
                           dist.N,sum(v[1:]>=v[0]-1e-10),"-","-",meta[p],p])
    out=[]
    for (kind,gap),values in sorted(groups.items()):
        sheets=sorted({t[0] for t in values})
        bysheet={s:np.mean([v for sheet,p,n,v in values if sheet==s],axis=0) for s in sheets}
        for rule in ("Pages","Sheets"):
            def avg(skip):
                if rule=="Pages":
                    return np.mean([v for sheet,p,n,v in values if sheet!=skip],axis=0)
                return np.mean([v for s,v in bysheet.items() if s!=skip],axis=0)
            v=avg(None)
            removed=[avg(s)[0] for s in sheets] if len(sheets)>1 else ["-"]
            row=[kind,gap,rule,len(sheets),len(values),sum(t[2] for t in values),sum(t[3][0]>0 for t in values),
                 v[0],*np.quantile(v[1:],[.025,.5,.975]),dist.N,sum(v[1:]>=v[0]-1e-10),
                 min(removed),max(removed),"-","-"]
            print(*[round(float(z),5) if isinstance(z,float) else z for z in row])
            out.append(row)
    with (grid.ROOT/"meaning/room-balance.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("kind gap rule sheets pages pairs positive book low mid high tries above least most sheet page".split())
        for r in out+detail:
            w.writerow([round(float(z),6) if isinstance(z,float) else z for z in r])
    print(len(out+detail))


if __name__=="__main__":
    main()
