"""Weight each switch between sections equally and test a pile per gathering.

    python tools/pages-boundary.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import random
from statistics import mean

apart = importlib.import_module("pages-apart")
grid = apart.grid


def trios(meta):
    bypos = {r[-1]:p for p,r in meta.items()}
    sheet = {r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT) if r["page"] in meta}
    for i,p in sorted(bypos.items()):
        h,style,section,_,_ = meta[p]
        for gap in range(1,11):
            v = [q for j in range(i-gap,i+gap+1) if (q:=bypos.get(j)) and meta[q][:2]==(h,style)]
            if meta[v[0]][-1]!=i-gap or meta[v[-1]][-1]!=i+gap:
                continue
            switches = [(a,b) for a,b in zip(v,v[1:]) if meta[a][2]!=meta[b][2]]
            if len(switches)!=1:
                continue
            a,b = v[0],v[-1]
            if meta[a][2]!=section:
                a,b = b,a
            assert meta[a][2]==section!=meta[b][2]
            sheets = {sheet[p],sheet[a],sheet[b]}
            yield p,a,b," to ".join(switches[0]),len(sheets)==3,len({s[0] for s in sheets})==1


def imitation(rng,meta,words,needed):
    pool = defaultdict(list)
    for p,(h,s,part,g,pos) in meta.items():
        pool[h,s].extend(words[p])
    piles,book = {},{}
    for p in sorted(needed):
        h,s,part,g,pos = meta[p]
        if (h,s,g) not in piles:
            piles[h,s,g] = rng.choices(pool[h,s],k=150)
        book[p] = rng.choices(piles[h,s,g],k=len(words[p]))
    return book


def differences(triples,book):
    prof = {p:{w:apart.prob(len(ws),c) for w,c in apart.Counter(ws).items()} for p,ws in book.items()}
    return [sum(t*(prof[a].get(w,0)-prof[b].get(w,0)) for w,t in prof[p].items())
            for p,a,b,*_ in triples]


def main():
    rng = random.Random(217)
    meta,words = apart.sample()
    triples = list(trios(meta))
    needed = {q for trio in triples for q in trio[:3]}
    actual = differences(triples,words)
    junk = [differences(triples,imitation(rng,meta,words,needed)) for i in range(500)]
    rows = []
    for subset,draw in (("All",lambda a,b:True),("Separate sheets",lambda a,b:a),
                        ("One gathering",lambda a,b:b),("Both",lambda a,b:a and b)):
        indices = defaultdict(list)
        for i,(p,a,b,edge,apart_sheet,same_group) in enumerate(triples):
            if draw(apart_sheet,same_group):
                indices[edge].append(i)
        if not indices:
            rows.append([subset,"None",0,0,"No pairs","No pairs","No pairs"])
            continue
        for name in list(indices)+["Equal weight"]:
            groups = indices if name=="Equal weight" else {name:indices[name]}
            def avg(vals):
                return mean(mean(vals[i] for i in ids) for ids in groups.values())
            obs = avg(actual)
            ctrl = [avg(v) for v in junk]
            rows.append([subset,name,len(groups),sum(map(len,groups.values())),
                         f"{obs:.4f}",f"{mean(ctrl):.4f}",sum(x>=obs for x in ctrl)])
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/pages-boundary.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("scope switch count groups real dummy ashigh".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
