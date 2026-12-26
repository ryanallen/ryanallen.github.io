"""Check whether one spelling, sheet or hand dominates the clear readings.

    python tools/room-take-out.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

eyes=importlib.import_module("room-all-eyes")
N=5000


def sample(rng):
    meta={r["page"]:r for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    groups,prior,new,rows,errors=eyes.measure()
    records=prior|new
    for group in groups:
        take=[t for t in group if records[t][1]=="Clear"]
        if len({t[4] for t in take})!=2:
            continue
        take.sort(key=lambda t:t[4])
        p=take[0][0].stem.split("-")[1]
        w=take[0][3]
        n=sum(t[4]=="Full" for t in take)
        widths=np.array([records[t][0] for t in take])
        idx=np.tile(np.arange(len(take)),(N+1,1))
        idx[1:]=rng.permuted(idx[1:],axis=1)
        real=np.log(widths[idx])
        fake=np.log(np.median(widths)+rng.choice(errors,(N,len(take)))*rng.choice([-1,1],(N,len(take))))
        fields={"Page":p,"Sheet":meta[p]["sheet"],"Hand":meta[p]["hand"],"Word":w,
                "Length":"Short" if len(grid.eva_signs(w))<=2 else "Long"}
        for i in range(n):
            yield fields,real[:,i]-real[:,n:].mean(axis=1),fake[:,i]-fake[:,n:].mean(axis=1)


def main():
    data=list(sample(np.random.default_rng(455)))
    assert len(data)==37
    rows=[]
    def add(name,k,subset):
        d=np.mean([v for f,v,s in subset],axis=0)
        fixed=np.mean([s for f,v,s in subset],axis=0)
        row=[name,k,len(subset),100*np.expm1(d[0]),*list(100*np.expm1(np.quantile(d[1:],[.025,.975]))),
             N,sum(d[1:]<=d[0]+1e-10),sum(abs(d[1:])>=abs(d[0])-1e-10),
             sum(fixed<=d[0]+1e-10),sum(abs(fixed)>=abs(d[0])-1e-10)]
        rows.append([round(float(x),6) if isinstance(x,float) else x for x in row])
    add("All","All",data)
    for key in ("Page","Sheet","Word","Hand","Length"):
        start=len(rows)
        for k in sorted({f[key] for f,v,s in data}):
            if key in ("Hand","Length"):
                add(key,k,[(f,v,s) for f,v,s in data if f[key]==k])
            else:
                add("Omit "+key,k,[(f,v,s) for f,v,s in data if f[key]!=k])
        group=sorted(rows[start:],key=lambda r:r[3])
        if key in ("Hand","Length"):
            for r in group:
                print(*r)
        else:
            print(key,len(group),group[0],group[-1])
    with (grid.ROOT/"meaning/room-take-out.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("rule item n percent low high tries below either fixed both".split())
        w.writerows(rows)
    print(rows[0],len(rows))


if __name__=="__main__":
    main()
