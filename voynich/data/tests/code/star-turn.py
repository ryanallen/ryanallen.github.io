"""Compare the page turn with other paragraph breaks on the same leaf.

    python tools/star-turn.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

src=importlib.import_module("star-chunks")
N=5000


def gaps(bits,d):
    counts=np.vstack([np.zeros(3),bits.cumsum(axis=0)])
    return abs(counts[d+50]+counts[d-50]-2*counts[d]).sum(axis=1)/150


def random_turn(rng,paras,n):
    order=rng.permuted(np.tile(np.arange(len(paras)),(N,1)),axis=1)
    lens=np.array(list(map(len,paras)))
    assert (lens[order[:,:n]].sum(axis=1)>=50).all()
    assert (lens[order[:,n:]].sum(axis=1)>=50).all()
    def total(indices,front):
        table=np.zeros((len(paras),51,3),dtype=int)
        for j,p in enumerate(paras):
            part=p[::-1] if front else p
            table[j,1:min(len(p),50)+1]=part[:50].cumsum(axis=0)
        left=np.full(N,50)
        sums=np.zeros((N,3),dtype=int)
        for col in indices.T:
            take=np.minimum(left,lens[col])
            sums+=table[col,take]
            left-=take
            if not left.any():
                break
        return sums
    return abs(total(order[:,:n][:,::-1],True)-total(order[:,n:],False)).sum(axis=1)/150


def fake_turn(rng,paras,n):
    def fake(chunks,front):
        left=50
        total=np.zeros((N,3),dtype=int)
        for chunk in chunks[::-1] if front else chunks:
            take=min(left,len(chunk))
            total+=chunk[rng.integers(len(chunk),size=(N,take))].sum(axis=1)
            left-=take
            if not left:
                break
        return total
    return abs(fake(paras[:n],True)-fake(paras[n:],False)).sum(axis=1)/150


def rows():
    data=list(src.groups())[2:]
    rng=np.random.default_rng(479)
    tests=[]
    for (name,a),(back,b) in zip(data[::2],data[1::2]):
        n=len(a)
        chunks=[np.array([src.indicators(w)[1:] for line in p for w in line],int) for p in a+b]
        text=np.vstack(chunks)
        breaks=np.cumsum(list(map(len,chunks)))[:-1]
        use=(breaks>=50)&(breaks<=len(text)-50)
        vals=gaps(text,breaks[use])
        obs=gaps(text,breaks[n-1:n])[0]
        for k,v in zip(np.where(use)[0]+1,vals):
            yield [name[:-1],k,"Turn" if k==n else "Break",v]+["-"]*5
        moved=random_turn(rng,chunks,n)
        made=fake_turn(rng,chunks,n)
        tests.append((obs,moved,made))
        yield [name[:-1],n,"Compare",obs,len(vals),sum(vals>=obs),N,
               sum(moved>=obs),sum(made>=obs)]
    high,moved,made=[np.max(x,axis=0) for x in zip(*tests)]
    yield ["All","-","Biggest",high,"-","-",N,sum(moved>=high),sum(made>=high)]


def main():
    with (grid.ROOT/"meaning/star-turn.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("leaf after kind difference places large tries moved made".split())
        vals=list(rows())
        for row in vals:
            w.writerow([round(float(v),6) if isinstance(v,float) else v for v in row])
            if row[6]!="-":
                print(*row)
        print(len(vals))


if __name__=="__main__":
    main()
