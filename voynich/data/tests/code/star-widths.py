"""Compare every paragraph break using three word counts in three copies.

    python tools/star-widths.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

source=importlib.import_module("star-chunks")
reader=importlib.import_module("labels-readers")
N=2000
sizes=(25,50,100)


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
                        paras[-1].extend(source.indicators(w)[1:] for w in
                                         grid.words_of(other[loc]["body"],False) if w.isalpha())
            book[front[:-1]]=(turn,paras)
        yield key,book


def compare(book,rng):
    results={size:[] for size in sizes}
    for leaf,(turn,paras) in book.items():
        matrix=[]
        for p in paras:
            order=np.tile(np.arange(len(p)),(N+1,1))
            order[1:]=rng.permuted(order[1:],axis=1)
            matrix.append(np.asarray(p,dtype=np.int16)[order])
        sums=np.cumsum(np.concatenate(matrix,axis=1),axis=1,dtype=np.int16)
        sums=np.pad(sums,((0,0),(1,0),(0,0)))
        cuts=np.cumsum(list(map(len,paras)))[:-1]
        for size in sizes:
            idx=np.where((cuts>=size)&(cuts+size<sums.shape[1]))[0]
            q=cuts[idx]
            delta=(2*sums[:,q]-sums[:,q+size]-sums[:,q-size])/size
            score=abs(delta).mean(axis=2)
            results[size].append(score)
            if leaf=="f111":
                t=list(idx).index(turn-1)
                results[-size]=(delta[0,t],score[:,t])
    all_scores=np.hstack([v for size in sizes for v in results[size]])
    for size in sizes:
        delta,test=results[-size]
        other=np.hstack(results[size])
        threshold=test[0]-1e-10
        yield [size,*delta,test[0],other.shape[1],sum(other[0]>=threshold),
               other[0].max(),N,sum(test[1:]>=threshold),sum(other[1:].max(axis=1)>=threshold),
               sum(all_scores[1:].max(axis=1)>=threshold)]


def main():
    rng=np.random.default_rng(481)
    with (grid.ROOT/"meaning/star-widths.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy words dy ed al mean breaks big largest tries turn any across".split())
        for key,book in copies():
            for r in compare(book,rng):
                row=[key]+[round(float(v),6) if isinstance(v,float) else v for v in r]
                print(*row)
                w.writerow(row)


if __name__=="__main__":
    main()
