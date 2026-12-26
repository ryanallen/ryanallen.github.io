"""Compare changes against other breaks and other sample sizes.

    python tools/star-rank.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

source=importlib.import_module("star-chunks")
reader=importlib.import_module("labels-readers")
N=9999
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
                        paras[-1].append([source.indicators(w)[1:] for w in
                                         grid.words_of(other[loc]["body"],False) if w.isalpha()])
            book[front[:-1]]=(turn,paras)
        yield key,book



def shuffle(p,kind,rng):
    words=np.array([w for line in p for w in line],dtype=np.int16)
    size=len(p) if kind=="Lines" else len(words)
    order=np.tile(np.arange(size,dtype=np.int16),(N+1,1))
    order[1:]=rng.permuted(order[1:],axis=1)
    if kind=="Lines":
        lengths=np.array(list(map(len,p)))
        ends=np.cumsum(lengths)
        starts=ends-lengths
        shifts=starts[order]-(np.cumsum(lengths[order],axis=1)-lengths[order])
        indices=np.repeat(shifts.ravel(),lengths[order].ravel()).reshape(N+1,-1)
        order=indices+np.arange(len(words))
    assert np.array_equal(words[order[0]],words)
    return words[order]


def compare(book,kind,rng):
    extreme=np.full(N+1,N+1,dtype=int)
    records=[]
    for leaf,(turn,paras) in book.items():
        bits=np.concatenate([shuffle(p,kind,rng) for p in paras],axis=1)
        sums=np.pad(bits.cumsum(axis=1,dtype=np.int16),((0,0),(1,0),(0,0)))
        breaks=np.cumsum([sum(map(len,p)) for p in paras])[:-1]
        for size in sizes:
            for j,q in enumerate(breaks,1):
                if q<size or q+size>=sums.shape[1]:
                    continue
                scores=abs(2*sums[:,q]-sums[:,q-size]-sums[:,q+size]).sum(axis=1)
                ranks=np.bincount(scores)[::-1].cumsum()[::-1][scores]
                extreme=np.minimum(extreme,ranks)
                records.append((leaf,j,"Turn" if j==turn else "Break",size,scores[0]/(3*size),ranks[0]))
    dist=np.bincount(extreme,minlength=N+2).cumsum()
    for leaf,j,place,size,score,rank in sorted(records,key=lambda r:r[-1]):
        yield [kind,leaf,j,place,size,round(score,6),rank,dist[rank],N+1,len(records)]


def main():
    rng=np.random.default_rng(482)
    with (grid.ROOT/"meaning/star-rank.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy moved leaf after place size score rank best orders checks".split())
        count=0
        for key,book in copies():
            for kind in ("Words","Lines"):
                for i,row in enumerate(compare(book,kind,rng)):
                    w.writerow([key]+row)
                    count+=1
                    if i<2 or row[1]=="f111" and row[3]=="Turn":
                        print(key,*row)
        print(count)


if __name__=="__main__":
    main()
