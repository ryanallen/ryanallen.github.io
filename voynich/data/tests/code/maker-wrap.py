"""Move whole words to fit a paragraph width, leaving their order unchanged.

    python tools/maker-wrap.py sources/corpora SCRATCH

Use maker-split.py's odd books and the matching scores from maker-spread.py.
"""
from concurrent.futures import ProcessPoolExecutor
from collections import defaultdict
import csv
from functools import lru_cache
import importlib
from pathlib import Path
from statistics import mean
import sys
from unittest.mock import patch

spread=importlib.import_module("maker-spread")
grid=spread.grid
d=spread.d


@lru_cache(None)
def width(word):
    return len(spread.split.trial.maker.edge.signs({"body":word}))


def wrap(para):
    if len(para)<2:
        return para
    edge=max(sum(width(w)+1 for w in l) for l in para)
    out=[[]]
    space=edge
    for line in para:
        for word in line:
            cost=width(word)+1
            if cost>space:
                out.append([])
                space=edge
            out[-1].append(word)
            space-=cost
    assert sum(out,[])==sum(para,[])
    return out


def change(path):
    original=d.half(path,1)
    pages=defaultdict(list)
    for line in path.read_text(encoding="utf8").splitlines():
        key=line[1:].partition(".")[0]
        assert key in d.MID.T.DEV
        r,=grid.read_page(key,line,{})
        words=grid.words_of(r["body"],False)
        if words:
            pages[key].append((r["start"],r["end"],words))
    assert original==[[w for a,b,w in rows] for rows in pages.values()]
    out=[]
    changed=0
    for rows in pages.values():
        para=[]
        new=[]
        for a,b,words in rows:
            if a and para:
                lines=wrap(para)
                changed+=lines!=para
                new+=lines
                para=[]
            para.append(words)
            if b:
                lines=wrap(para)
                changed+=lines!=para
                new+=lines
                para=[]
        lines=wrap(para)
        changed+=lines!=para
        out.append(new+lines)
    assert [sum(p,[]) for p in out]==[sum(p,[]) for p in original]
    return out,changed


def job(path):
    pages,n=change(path)
    with patch.object(d,"half",return_value=pages):
        return d.measure((path,1)),n


def main():
    folder=Path(sys.argv[2]).resolve()
    old={(int(r["seed"]),r["test"]):r for r in grid.read_tsv(grid.ROOT/"meaning/maker-spread.tsv")
         if r["setting"]=="Usual"}
    seeds=sorted({s for s,k in old})
    assert len(seeds)==12
    paths=[spread.split.filename(folder,"Usual",s) for s in seeds]
    changes=[]
    with ProcessPoolExecutor(3) as pool:
        for s,(values,n) in zip(seeds,pool.map(job,paths)):
            for k,step in d.STEP.items():
                r=old[s,k]
                diff=(values[k]-float(r["target"]))/step
                changes.append([s,n,k,r["score"],f"{values[k]:.8f}",r["capped"],f"{min(60,diff**2):.6f}"])
    stats=[]
    for k in d.STEP:
        rows=[r for r in changes if r[2]==k]
        stats.append([k,sum(r[3]!=r[4] for r in rows),
                      mean(float(r[5]) for r in rows),mean(float(r[6]) for r in rows)])
    print("No difference",[r[0] for r in stats if not r[1]])
    print("Biggest changes",sorted(stats,key=lambda r:-abs(r[3]-r[2]))[:6])
    print("Changed paragraphs",sum({r[0]:r[1] for r in changes}.values()))
    print("Mean squared misses",mean(float(r[5]) for r in changes),mean(float(r[6]) for r in changes))
    with (grid.ROOT/"meaning/maker-wrap.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("seed paragraphs test old new before after".split())
        w.writerows(changes)


if __name__=="__main__":
    main()
