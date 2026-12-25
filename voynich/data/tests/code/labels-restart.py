"""Choose and shuffle seven-entry stretches separately in each copy.

    python tools/labels-restart.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
import re

runs=importlib.import_module("labels-runs")
readers=importlib.import_module("labels-readers")


def blocks(lines,split):
    pages=defaultdict(dict)
    for r in lines:
        if r["sequence"] or r["unit"]!="L":
            continue
        p=r["page"]
        assert p in readers.t.WORKING_PAGES
        k=int(r["locus"].split(".")[1])
        words=grid.words_of(r["body"],split)
        if words and all(re.fullmatch(r"(?:[a-z]|@\d{3})+",w) for w in words):
            assert k not in pages[p]
            pages[p][k]=[tuple(grid.eva_signs(w)) for w in words]
    for p,d in sorted(pages.items()):
        for start in sorted(d):
            if start-1 in d:
                continue
            entries=[]
            while start+len(entries) in d:
                entries.append(d[start+len(entries)])
            if len(entries)>=7 and sum(map(len,entries))>=len(entries)+2:
                yield p,start,entries


def trial(source,name,split,fixed):
    rng=np.random.default_rng(347+int(fixed))
    best={g:np.full(runs.N+1,-1) for g in ("f75v","Elsewhere")}
    observed=defaultdict(list)
    for p,start,entries in blocks(source,split):
        g="f75v" if p=="f75v" else "Elsewhere"
        counts,scores=runs.scores(entries,rng,fixed)
        top=np.where(counts==9,scores,-1).max(axis=1)
        np.maximum(best[g],top,out=best[g])
        for j in np.flatnonzero(counts[0]==9):
            observed[g].append((int(scores[0,j]),p,start+int(j)))
    for g,hi in best.items():
        matches=observed[g]
        assert hi[0]==max((s for s,p,i in matches),default=-1)
        winners=" ".join(f"{p}.{i}" for s,p,i in matches if s==hi[0]) or "-"
        if fixed:
            assert np.all((hi>=0)==bool(matches))
        yield [name,"Split" if split else "Join","Same sizes" if fixed else "Free",g,
               len(set(p for s,p,i in matches)),len(matches),sum(s>=4 for s,p,i in matches),
               int(hi[0]) if matches else "-",winners,runs.N,int((hi[1:]>=0).sum()),
               int((hi[1:]>=hi[0]).sum()) if matches else "-",int((hi[1:]>=4).sum())]


def main():
    rows=[]
    for name,path in [("ZL",None),("IT","IT2a-n.txt"),("RF","RF1b-e.txt")]:
        data=list(readers.read(path,readers.t.WORKING_PAGES)) if path else grid.read_voynich()
        for split in [False,True]:
            for fixed in [False,True]:
                rows.extend(trial(data,name,split,fixed))
    for row in rows:
        print(*row)
    with (grid.ROOT/"meaning/labels-restart.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy spaces rule group pages windows four best winners trials possible high match".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
