"""Count every reassignment of a reader's tall signs at disputed sites.

    python tools/loop-shuffle.py sources/corpora
"""
from collections import Counter,defaultdict
from functools import lru_cache
import csv
import importlib
from itertools import combinations,permutations
from math import comb
import grid
lr=importlib.import_module("loop-readings")
letters="tkpf"


def join(a,b):
    out=Counter()
    for i,x in a.items():
        for j,y in b.items():
            out[i+j]+=x*y
    return out


def count(pairs):
    a,b=map(Counter,zip(*pairs))
    groups=sorted(a.items(),key=lambda t:-t[1])

    @lru_cache(None)
    def ways(i,left):
        if i==len(groups):
            return Counter({0:1}) if not sum(left) else Counter()
        u,n=groups[i]
        if left[u]>sum(left)-n:
            return Counter()
        j,k,h=[z for z in range(4) if z!=u]
        out=Counter()
        for x in range(min(n,left[j])+1):
            for y in range(max(0,n-x-left[h]),min(n-x,left[k])+1):
                z=n-x-y
                other=list(left)
                other[j]-=x
                other[k]-=y
                other[h]-=z
                score=left[u^1]-other[u^1]
                mult=comb(n,x)*comb(n-x,y)
                for v,m in ways(i+1,tuple(other)).items():
                    out[v+score]+=mult*m
        return out

    dist=ways(0,tuple(b[i] for i in range(4)))
    assert dist[sum(u^1==v for u,v in pairs)]>0
    return dist


def test():
    pair=[(0,1),(0,1),(1,0),(2,3),(2,0),(3,2),(1,3)]
    a,b=zip(*pair)
    brute=Counter(sum(u^1==v for u,v in zip(a,t)) for t in set(permutations(b))
                  if all(u!=v for u,v in zip(a,t)))
    assert count(pair)==brute


def main():
    test()
    raw=grid.read_voynich()
    starts={r["locus"]:r["start"] for r in raw}
    keys=lr.rs.readers.t.DEV
    copies=[("ZL",lr.read(raw)),("IT",lr.read(lr.rs.readers.read("IT2a-n.txt",keys))),
            ("RF",lr.read(lr.rs.readers.read("RF1b-e.txt",keys)))]
    rows=[]
    for (name,one),(alt,other) in combinations(copies,2):
        different=[r for r in lr.compare(one,other) if r[-1]!=r[-2]]
        for mode in ("All","Line type","Following letter","Both","Page"):
            part=defaultdict(list)
            for loc,i,j,w,y,strict,u,v in different:
                start=starts.get(loc,None)
                following=w[j:j+1] or "."
                k={"All":None,"Line type":start,"Following letter":following,
                   "Both":(start,following),"Page":loc.split(".")[0]}[mode]
                part[k].append((letters.index(u),letters.index(v)))
            scores=Counter({0:1})
            seen=stuck=0
            for group in part.values():
                seen+=sum(u^1==v for u,v in group)
                dist=count(group)
                if len(dist)==1:
                    stuck+=len(group)
                scores=join(scores,dist)
            total=sum(scores.values())
            mean=sum(k*v for k,v in scores.items())/total
            high=sum(v for k,v in scores.items() if k>=seen)
            rows.append([name,alt,mode,len(different),seen,round(mean,3),min(scores),max(scores),
                         stuck,str(high),str(total),format(high/total,".5g")])
            print(*rows[-1][:9],rows[-1][-1])
    with (grid.ROOT/"meaning/loop-shuffle.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("first second split n seen average low high fixed hits all share".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
