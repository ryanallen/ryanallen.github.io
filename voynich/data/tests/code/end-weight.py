"""Measure the effect of each choice weight with all five proposals fixed.

    python tools/end-weight.py sources/corpora SCRATCH
"""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import grid
import importlib
import json
from pathlib import Path
import re
import sys

maker=importlib.import_module("end-maker")
trial=maker.trial
fields="usual length lean opener equal double".split()


def instrument(folder):
    maker.instrument(folder)
    script=(folder/"end-maker.mjs").read_text(encoding="utf8")
    source="this.offered=c.slice();"
    assert script.count(source)==1
    script=script.replace(source,"""this.offered=c.map((v,j)=>{
      const n=letters(v).length;
      const size=by[Math.min(n,10)]??1;
      const line=Math.exp(lean*(n-4.8));
      const rare=firstLine && i>0 && (T.words[v]||0)>=p.fl_rare_min*this.total ? Math.exp(-p.fl_rare):1;
      if (size*line*rare!==wt[j]) throw Error('weights');
      return [v,wt[j],line*rare,size*rare,size*line,1,v.length===1?2*wt[j]:wt[j]];
    });""")
    dest=folder/"end-weight.mjs"
    dest.write_text(script,encoding="utf8")
    trial.node=trial.node.replace("end-maker.mjs","end-weight.mjs")


def one(seed,folder,keys,meta,base,reference):
    path=folder/f"end-weight-{seed}.txt"
    trial.make((keys,"Usual",seed,path))
    assert path.read_bytes()==maker.split.filename(folder,"Usual",seed).read_bytes()
    stats=defaultdict(Counter)
    records=json.loads(Path(str(path)+".json").read_text(encoding="utf8"))
    for p,locus,end,choices,before,after in records:
        loc=locus.partition(",")[0]
        if loc not in base:
            continue
        c=stats[maker.rowkey(meta,p,end)]
        c["before"]+=len(before)==1
        c["after"]+=len(after)==1
        if not choices:
            continue
        c["invent"]+=1
        c["chosen"]+=len(before)==1
        for key,values in zip(fields,zip(*(r[1:] for r in choices))):
            numerator=sum(v for r,v in zip(choices,values) if len(r[0])==1)
            c[key]+=numerator/sum(values)
    rows=[]
    for (group,closes),c in sorted(stats.items()):
        key=seed,group,"End" if closes else "Continues"
        prior=reference[key]
        assert all(c[k]==int(prior[k]) for k in ("chosen","before","after","invent"))
        assert abs(c["equal"]-int(prior["short"])/5)<1e-7
        rows.append([*key,c["invent"],c["chosen"],*[round(c[k],5) for k in fields]])
    return rows


def main():
    folder=Path(sys.argv[2]).resolve()
    instrument(folder)
    working,_=trial.maker.working()
    keys=[p for p in working if (86 if p=="fRos" else int(re.match(r"f(\d+)",p)[1]))%2]
    meta={}
    base={}
    for r in grid.read_voynich():
        if r["page"] in keys and r["unit"]=="P" and not r["sequence"]:
            meta[r["page"]]=r
            if grid.words_of(r["body"],False):
                base[r["locus"]]=True
    ref={(int(r["book"]),r["pages"],r["kind"]):r for r in grid.read_tsv(grid.ROOT/"meaning/end-maker.tsv")}
    rows=[]
    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(lambda s:one(s,folder,keys,meta,base,ref),range(18400,18412)):
            rows.extend(batch)
    print(fields)
    for g in ("Plants 1","Plants 2","Other"):
        for k in ("Continues","End"):
            block=[r for r in rows if r[1:3]==[g,k]]
            print(g,k,[round(sum(col),3) for col in zip(*(r[3:] for r in block))])
    with (grid.ROOT/"meaning/end-weight.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow(["book","pages","kind","invent","picked",*fields])
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
