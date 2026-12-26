"""Inspect the two selected breaks, keeping paragraph edges fixed.

    python tools/star-edges.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

source=importlib.import_module("star-chunks")
reader=importlib.import_module("labels-readers")
from collections import Counter
N=5000


def copies():
    pages=[p for p,g in list(source.groups())[2:]]
    def lines(items):
        return {r["locus"]:r for r in items if r["unit"]=="P" and not r["sequence"] and r["page"] in pages}
    base=lines(grid.read_voynich())
    assert len(base)==589
    for key,name in [("ZL",None),("IT","IT2a-n.txt"),("RF","RF1b-e.txt")]:
        other=lines(reader.read(name,set(pages))) if name else base
        assert base.keys()==other.keys()
        book={}
        for front,back in zip(pages[::2],pages[1::2]):
            paras=[]
            for side in (front,back):
                if side==back:
                    turn=len(paras)
                for loc,row in base.items():
                    if row["page"]==side:
                        if row["start"]:
                            paras.append([])
                        paras[-1].append([w for w in
                                         grid.words_of(other[loc]["body"],False) if w.isalpha()])
            book[front[:-1]]=(turn,paras)
        yield key,book



def shuffle(p,rng):
    words=np.array([source.indicators(w)[1:] for line in p for w in line],dtype=np.int16)
    size=len(p)
    order=np.tile(np.arange(size,dtype=np.int16),(N+1,1))
    order[1:,1:-1]=rng.permuted(order[1:,1:-1],axis=1)
    if size:
        lengths=np.array(list(map(len,p)))
        ends=np.cumsum(lengths)
        starts=ends-lengths
        shifts=starts[order]-(np.cumsum(lengths[order],axis=1)-lengths[order])
        indices=np.repeat(shifts.ravel(),lengths[order].ravel()).reshape(N+1,-1)
        order=indices+np.arange(len(words))
    assert np.array_equal(words[order[0]],words)
    return words[order]


def rates(words):
    return np.mean([source.indicators(w)[1:] for w in words],axis=0)


def rows(book,rng):
    best=np.full(N+1,N+1)
    targets={}
    for leaf,(turn,paras) in book.items():
        matrix=np.concatenate([shuffle(p,rng) for p in paras],axis=1)
        sums=np.pad(matrix.cumsum(axis=1,dtype=np.int16),((0,0),(1,0),(0,0)))
        ends=np.cumsum([sum(map(len,p)) for p in paras])[:-1]
        for j,q in enumerate(ends,1):
            if q<50 or q+50>=sums.shape[1]:
                continue
            scores=abs(2*sums[:,q]-sums[:,q-50]-sums[:,q+50]).sum(axis=1)
            ranks=np.bincount(scores)[::-1].cumsum()[::-1][scores]
            best=np.minimum(best,ranks)
            if (leaf,j) in (("f111",6),("f108",20)):
                assert turn==(6 if leaf=="f111" else 14)
                words=[w for p in paras for line in p for w in line][q-50:q+50]
                targets[leaf]=words,ranks[0]
    assert len(targets)==2
    for name,(words,rank) in targets.items():
        for start in range(0,100,10):
            part=words[start:start+10]
            yield [name,"Ten",start-50,len(set(part)),"-",*np.rint(rates(part)*10).astype(int)]+["-"]*4
        ct=Counter(words)
        for rule in ("All","Once each","Singles"):
            a,b=words[:50],words[50:]
            if rule=="Once each":
                a,b=list(dict.fromkeys(a)),list(dict.fromkeys(b))
            if rule=="Singles":
                a,b=[w for w in a if ct[w]==1],[w for w in b if ct[w]==1]
            diff=rates(a)-rates(b)
            checks=[N,rank-1,sum(best<=rank)-1] if rule=="All" else ["-"]*3
            yield [name,rule,"-",len(a),len(b),*diff,abs(diff).mean(),*checks]


def main():
    rng=np.random.default_rng(484)
    with (grid.ROOT/"meaning/star-edges.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy leaf type start before after dy ed al change tries one any".split())
        for key,book in copies():
            for row in rows(book,rng):
                out=[key]+[round(float(v),6) if isinstance(v,float) else v for v in row]
                w.writerow(out)
                if row[1]!="Ten" or key=="ZL":
                    print(*out)


if __name__=="__main__":
    main()
