"""Check selected repeats in other transcriptions and after reordering words.

    python tools/stack-readers.py sources/corpora
"""
import csv
import grid
import importlib
import random

reader=importlib.import_module("labels-readers")
edge=importlib.import_module("stack-edges")
N=2000


def counts(words,target):
    found=[]
    for j in range(len(words)):
        if sum(words[j:j+6],())[:6]==target:
            found.append(j+2)
    return found


def load(lines,locs):
    out={}
    for r in lines:
        l=r["locus"]
        if l in locs and r["unit"]=="P" and not r["sequence"]:
            assert l not in out
            ws=grid.words_of(r["body"],False)
            out[l]=[edge.signs({"body":w}) for w in ws[1:-1]]
    return out


def sample():
    items=[r for r in grid.read_tsv(grid.ROOT/"meaning/stack-once.tsv")
           if r["group"]=="Pair" and r["apart"]=="1"]
    assert len(items)==6
    locs={r[k] for r in items for k in ("upper","lower")}
    pages={l.split(".")[0] for l in locs}
    assert pages<=reader.t.DEV and pages<={r["page"] for r in grid.read_tsv(grid.HOLDOUT)
                                          if r["set"]=="development"}
    sources=[("ZL",load(grid.read_voynich(),locs))]
    for label,path in [("Takahashi","IT2a-n.txt"),("Reference","RF1b-e.txt")]:
        sources.append((label,load(reader.read(path,pages),locs)))
    return items,sources


def main():
    rng=random.Random(385)
    items,sources=sample()
    rows=[]
    for r in items:
        a,b=r["upper"],r["lower"]
        targets=set(r["letters"].split(" / "))
        assert len(targets)==1
        target=tuple(targets.pop().split())
        size=int(r["repeats"])
        for label,book in sources:
            row=[a,b," ".join(target),size,label]
            if a not in book or b not in book:
                rows.append(row+["Missing"]*8)
                print(label,"Missing",a,b)
                continue
            u,v=book[a].copy(),book[b].copy()
            hits=[counts(w,target) for w in (u,v)]
            total=len(hits[0])*len(hits[1])
            if label=="ZL":
                assert total>=size
            full=sum(1 for words in (u,v) if any(w[:6]==target for w in words))
            kept=more=0
            for _ in range(N):
                rng.shuffle(u)
                rng.shuffle(v)
                k=len(counts(u,target))*len(counts(v,target))
                kept+=int(k>0)
                more+=int(k>=size)
            row.extend([*(", ".join(map(str,h)) or "None" for h in hits),
                        total,full,N,kept,more,int(total>=size)])
            rows.append(row)
            print(*row)
    with (grid.ROOT/"meaning/stack-readers.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("upper lower signs measured book top bottom hits whole trials kept more enough".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
