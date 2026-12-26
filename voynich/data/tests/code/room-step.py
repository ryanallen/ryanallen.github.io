"""Do neighboring lines tend to stop at the same place on the right?

    python tools/room-step.py sources/corpora
"""
import grid
import csv
import importlib
import numpy as np

eleven=importlib.import_module("room-eleven")
N=20000


def score(x,y):
    z=x-x.mean(axis=1,keepdims=True)
    total=(z*z).sum(axis=1)
    h=y-y.mean()
    slope=abs(z@h)/np.sqrt((h@h)*total)
    k=np.arange(3,10)
    diff=z.cumsum(axis=1)[:,k-1]
    scale=12/(k*(12-k))
    return slope,diff**2*scale/total[:,None],-diff*scale


def pages():
    measured,_=eleven.measure()
    heights={l:y for p,l,x,y,g,b,u in eleven.sample() if p!="Drawn"}
    for p,ends in sorted(measured.items()):
        locations=sorted(ends,key=heights.get)
        y=np.array([heights[l] for l in locations])
        x=np.array([ends[l][0]/ends[l][2] for l in locations])
        assert len(x)==12
        yield p,locations,x,y


def check(v):
    return int(sum(v[1:]>=v[0]-1e-10))


def main():
    rng=np.random.default_rng(378)
    rows=[]
    data=[]
    for p,locations,x,y in pages():
        perm=rng.permuted(np.tile(x,(N,1)),axis=1)
        slope,f,shift=score(np.vstack((x,perm)),y)
        best=f.max(axis=1)
        data.append([best,slope])
        i=int(np.argmax(f[0]))
        opts=[("Best",i)]
        if p in ("f84r","f116r"):
            l={"f84r":"f84r.24","f116r":"f116r.8"}[p]
            opts.append(("Picture",locations.index(l)-2))
        for label,j in opts:
            assert 0<=j<=6
            rows.append([p,label,locations[j+2],locations[j+3],shift[0,j],f[0,j],N,
                         check(best if label=="Best" else f[:,j]),slope[0],check(slope)])
    joined=np.array(data)
    for k in (11,2):
        v,s=np.sort(joined,axis=0)[-k:].mean(axis=0)
        rows.append(["Together",str(k),"-","-","-",v[0],N,check(v),s[0],check(s)])
    for kind in ("Flat","Slant","Two edges"):
        h=np.arange(12)
        signal={"Flat":np.zeros(12),"Slant":h*3/11,"Two edges":3*(h>=6)}[kind]
        x=signal+rng.normal(0,.6,(N,12))
        s,f,_=score(x,h)
        best=f.max(axis=1)
        rows.append(["Drawn",kind,"-","-","-",np.median(best),N,int(sum(best>=.7)),
                     np.median(s),int(sum(s>=.7))])
    with (grid.ROOT/"meaning/room-step.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page cut above below move share tries matches slope ashigh".split())
        for row in rows:
            a=[round(float(v),5) if isinstance(v,float) else v for v in row]
            print(*a)
            w.writerow(a)
    print(len(rows))


if __name__=="__main__":
    main()
