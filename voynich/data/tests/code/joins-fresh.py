"""Test the trade margins on unpaired books from the default site writer.

    python tools/joins-fresh.py sources/corpora SCRATCH
"""
import csv
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import importlib
import sys
import grid

jp=importlib.import_module("joins-plants")
mt=importlib.import_module("maker-try")
both=jp.both
seeds=range(29400,29448)


def book(folder,seed):
    return folder/f"opening-{seed}.txt"


def evaluate(folder,seed,allowed):
    if seed:
        source=list(both.made(book(folder,seed)))
        name=str(seed)
    else:
        source=[r for r in grid.read_voynich() if r["page"] in allowed]
        name="ZL"
    assert all(r["page"] in allowed for r in source)
    table=both.test(name,list(both.openings(source)))
    pages=jp.prepare(source)
    scores=jp.run(name,"All",list(jp.select(pages,pages[1])))
    rows=[]
    for r in scores:
        letter=r[2]
        for scope in ("All","Without plants","Plants"):
            hits=[x for x in table if x[3]==letter and
                  (scope=="All" or (scope=="Plants")==(x[2]=="H"))]
            n=sum(x[5] for x in hits)
            k=sum(x[9] for x in hits)
            avg=round(sum(x[10] for x in hits),4)
            rows.append([name,scope,letter,n,k,avg,round(k-avg,4),
                         round(100*(k-avg)/n,4) if n else "None",r[8] if scope=="Plants" else "See plants"])
    return rows


def main():
    folder=Path(sys.argv[2]).resolve()
    keys,_=mt.maker.working()
    print("Plant pages",len(jp.plants),len(jp.plants&keys.keys()),sorted(jp.plants-keys.keys()),flush=True)
    jobs=[(list(keys),"Usual",s,book(folder,s)) for s in seeds]
    with ThreadPoolExecutor(3) as workers:
        for _,seed,by in workers.map(mt.make,jobs):
            assert set(by)==set(keys)
    rows=evaluate(folder,0,keys)
    for seed in seeds:
        rows.extend(evaluate(folder,seed,keys))
    for r in rows[:6]:
        group=[t for t in rows[6:] if t[1:3]==r[1:3] and t[3]]
        print(*r,len(group),sum(t[6]>=r[6] for t in group),sum(t[7]>=r[7] for t in group),
              sum(t[8]>=r[8] for t in group) if r[1]=="Plants" else "-")
    with (grid.ROOT/"meaning/joins-fresh.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("text section letter used found average extra rate middle".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
