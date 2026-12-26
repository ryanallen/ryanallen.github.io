"""Compare paragraph openers with other positions in real and invented writing."""
from collections import Counter,defaultdict
import csv
import grid
import numpy as np
import re

meta={r["page"]:r for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
prefix=tuple(("<"+p+".").encode() for p in sorted(meta))


def fake(path):
    with path.open("rb") as src:
        for raw in src:
            if raw.startswith(prefix):
                p=raw[1:].partition(b".")[0].decode()
                assert p in meta
                yield from grid.read_page(p,raw.decode().strip(),meta[p])


def corpus(data):
    seen={}
    for r in data:
        if r["unit"]!="P" or r["sequence"]:
            continue
        p,l=r["page"],r["locus"]
        assert p in meta and (p,l) not in seen
        seen[p,l]=r["start"],grid.words_of(r["body"],False)
    return seen


def books():
    root=grid.ROOT/"sources/controls"
    yield "Book",corpus(grid.read_voynich())
    for i in range(16):
        yield "Writer "+str(i+1),corpus(fake(root/f"web-fakes/web_{i}.txt"))
    for i in range(1,6):
        yield "Quadrada "+str(i),corpus(fake(root/f"quimqu-skribe/repo/scribe/manuscript_out/scribe_seed{i}.txt"))


def positions(data):
    for (p,l),(start,words) in data.items():
        for i,w in enumerate(words):
            if w.isalpha():
                yield (p,l,i),w


def compare(book,keep,rng):
    words=dict(positions(book))
    counts=Counter(words.values())
    groups=defaultdict(lambda:defaultdict(list))
    for (p,l,i) in sorted(keep):
        w=words[p,l,i]
        row=(int(i==0 and book[p,l][0]),int(counts[w]==1))
        groups["Page"][p].append(row)
        if i>0:
            continue
        signs=re.findall(r"c[ktpf]h|[cs]h|.",w)
        k=signs[0]
        n=len(signs)
        groups["Line"][p].append(row)
        groups["Length"][p,n].append(row)
        groups["First"][p,k].append(row)
        groups["Both"][p,n,k].append(row)
        r=meta[p]
        if r["hand"].isdigit():
            groups["Writer"][r["hand"],r["section"],r["currier"],n,k].append(row)
    for rule,bins in groups.items():
        hits=total=alone=0
        draws=np.zeros(3000,dtype=int)
        for rows in bins.values():
            m=sum(first for first,_ in rows)
            if not m:
                continue
            if m==len(rows):
                alone+=m
                continue
            hits+=sum(first*once for first,once in rows)
            total+=m
            k=sum(once for _,once in rows)
            draws+=rng.hypergeometric(k,len(rows)-k,m,3000)
        assert total and draws.max()<=total
        yield [rule,total,alone,hits,100*hits/total,100*draws.mean()/total,
               *np.quantile(100*draws/total,[.025,.975]),int(sum(draws>=hits))]


def main():
    data=dict(books())
    first=data["Book"]
    keep=set(positions_key for positions_key,_ in positions(first))
    for book in data.values():
        assert all(book[k][0]==first[k][0] for k in book.keys()&first.keys())
        keep.intersection_update(k for k,_ in positions(book))
    print(len(keep),sum(first[p,l][0] and i==0 for p,l,i in keep))
    rng=np.random.default_rng(520)
    rows=[]
    with (grid.ROOT/"meaning/first-once.tsv").open("w",encoding="utf8",newline="") as out:
        wr=csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("book rule total fixed once rate avg low high asmany".split())
        for name,d in data.items():
            for r in compare(d,keep,rng):
                row=[name]+[round(float(v),5) if isinstance(v,float) else v for v in r]
                rows.append(row)
                wr.writerow(row)
                if name=="Book":
                    print(*row,flush=True)
    for kind in ["Writer","Quadrada"]:
        for rule in ("Page","Line","Length","First","Both","Writer"):
            group=[r for r in rows if r[0].startswith(kind) and r[1]==rule]
            vals=np.array([[r[2],r[5],r[5]-r[6]] for r in group])
            print(kind,rule,vals.mean(axis=0).round(2),vals[:,2].min().round(2),vals[:,2].max().round(2))


if __name__=="__main__":
    main()
