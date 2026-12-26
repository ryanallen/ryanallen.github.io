"""Choose a margin for each fake page and compare eleven measurements.

    python tools/room-blend.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

order=importlib.import_module("room-order")
stretch=order.stretch
labels=["Spread","Strip","Space","Last","First","Split","Slope","Difference","Split spread","Slope spread","High"]
modes=("Fixed","Slope","Break","Equal","Moving","Three six two")


def compare(raw):
    ranks=[]
    for score in raw:
        _,ix,n=np.unique(np.round(score,10),return_inverse=True,return_counts=True)
        ranks.append(((np.cumsum(n)-(n+1)/2)[ix])/30)
    ranks=np.array(ranks)
    assert ranks.shape==(11,3001)
    def worst(a):
        dist=abs(a-50).max(axis=0)
        which=", ".join(np.array(labels[:len(a)])[np.isclose(abs(a[:,0]-50),dist[0])])
        return [which,dist[0],(dist[1:]>=dist[0]-1e-9).sum()]
    return [*ranks[:,0],*worst(ranks[:7]),*worst(ranks)]


def choices(rng):
    for i in range(3):
        yield np.full((11,500),i)
    yield rng.integers(3,size=(11,500))
    yield rng.integers(1,3,size=(11,500))
    take=rng.permuted(np.tile([0]*3+[1]*6+[2]*2,(500,1)),axis=1).T
    assert np.all((take==2).sum(axis=0)==2)
    yield take


def mix(src,take):
    out=src[0].copy()
    for i in (1,2):
        assert np.allclose(src[i][:,:,0],out[:,:,0])
        np.copyto(out[:,:,1:],src[i][:,:,1:],where=(take==i)[:,None,:])
    return out


def scores(x,y):
    return np.vstack((stretch.away.near.combine(x),y.mean(axis=0),order.measure(y)))


def main():
    data=stretch.away.sample()
    rows=[]
    originals=list(grid.read_tsv(grid.ROOT/"meaning/room-order.tsv"))
    for name in ("Agreed","All"):
        sets=stretch.opt.borrow.supply(name)
        rng=np.random.default_rng(390)
        out={(m,pct):[] for m in modes for pct in (3,4)}
        for trial in range(6):
            pages=[list(stretch.pages(data,sets,m,trial*100)) for m in modes[:3]]
            pick=list(choices(rng))
            for pct in (3,4):
                a,b,_=zip(*(stretch.adjust(p,pct) for p in pages))
                for mode,take in zip(modes,pick):
                    x,y=mix(a,take),mix(b,take)
                    out[mode,pct].append(scores(x,y))
        for (mode,pct),samples in out.items():
            assert all(np.allclose(s[:,0],samples[0][:,0]) for s in samples)
            raw=np.column_stack([samples[0][:,0],*[s[:,1:] for s in samples]])
            if mode=="Slope" or mode=="Break" and pct==4:
                check=next(r for r in originals if r["pool"]==name and r["mode"]==mode
                           and r["test"]=="Slope less split" and int(r["pct"])==pct)
                assert int((raw[7,1:]<raw[7,0]).sum())==int(check["below"])
            row=[name,mode,pct,*compare(raw)]
            rows.append([round(float(r),4) if isinstance(r,float) else r for r in row])
            print(*rows[-1],flush=True)
    with (grid.ROOT/"meaning/room-blend.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pool mode pct spread strip space last first split slope gap v w high worst dist far which away count".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
