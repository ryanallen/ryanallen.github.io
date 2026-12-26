"""Count the two written forms separately before qo and elsewhere.

    python tools/stack-forms.py sources/corpora
"""
import csv
import grid
import importlib
from collections import defaultdict
import numpy as np

copies=importlib.import_module("stack-copies")
reader=copies.readers.reader
N=5000


def sample():
    selected={r["line"] for r in grid.read_tsv(grid.ROOT/"meaning/stack-numbers.tsv") if r["line"]!="-"}
    pages={r["page"]:r["currier"] for r in grid.read_tsv(grid.HOLDOUT)
           if r["set"]=="development" and r["currier"] in ("A","B") and r["page"] in reader.t.DEV}
    variants={"chedy":("ch",0),"che@152y":("ch",1),"shedy":("sh",0),"she@152y":("sh",1)}
    for r in reader.read("RF1b-e.txt",set(pages)):
        if r["unit"]!="P" or r["sequence"]:
            continue
        words=grid.words_of(r["body"],False)
        for i in range(1,len(words)-2):
            w=words[i]
            if w in variants and "?" not in words[i+1][:2]:
                yield (pages[r["page"]],r["page"],r["locus"],r["locus"] in selected,
                       *variants[w],int(words[i+1].startswith("qo")))


def run(items,rng):
    groups=defaultdict(list)
    for style,p,l,selected,family,a,b in items:
        groups[p,family].append((a,b))
    if not groups:
        return [0]*7+["-"]*8
    raw=np.array([t[-2:] for t in items])
    a,b=raw.T
    x=(a*b).sum()
    count=np.zeros(N+1,dtype=int)
    useful=set()
    for (p,family),v in sorted(groups.items()):
        y,z=np.array(v).T
        if np.ptp(y) and np.ptp(z):
            useful.add(p)
        count[0]+=y@z
        count[1:]+=(rng.permuted(np.tile(y,(N,1)),axis=1)*z).sum(axis=1)
    assert count[0]==x
    missed=len(a)-b.sum()
    diff="-" if not b.sum() or not missed else (x/b.sum()-(a.sum()-x)/missed)*100
    return [len({p for p,f in groups}),len(useful),len(items),b.sum(),x,missed,a.sum()-x,diff,
            count[1:].mean(),*np.quantile(count[1:],[.025,.975]),N,
            sum(count[1:]>=x),sum(count[1:]<=x),sum(count[1:]==x)]


def main():
    data=list(sample())
    rng=np.random.default_rng(409)
    rows=[]
    for style in ("A","B","Both"):
        for sample_name in ("All","Other lines","Selected"):
            for group in ("ch","sh","Both"):
                subset=[t for t in data if style in ("Both",t[0]) and group in ("Both",t[4])
                        and sample_name in ("All","Selected" if t[3] else "Other lines")]
                if not subset:
                    continue
                row=[style,sample_name,group,*run(subset,rng)]
                rows.append([round(float(v),5) if isinstance(v,float) else v for v in row])
                print(*rows[-1])
    with (grid.ROOT/"meaning/stack-forms.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book sample group pages useful words q a other b diff avg low high tries above below ties".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
