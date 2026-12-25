"""Give one-letter endings twice the weight on continuing lines in first-hand plants.

    python tools/end-double.py sources/corpora SCRATCH

Run maker-split.py first. Only a scratch copy of the writer changes.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
import csv
import json
import grid
import importlib
from pathlib import Path
import re
from statistics import mean
import sys

spread=importlib.import_module("maker-spread")
split=spread.split
trial=split.trial
d=spread.d


def instrument(folder,pages):
    script=(grid.ROOT/"web/site/fake.js").read_text(encoding="utf8")
    a="let w = this.pick(c, wt);"
    assert script.count(a)==1
    script="const samplePages = new Set("+json.dumps(sorted(pages))+");\n"+script.replace(a,"""if (this.p.extra && end && i>0 && !l.pe && samplePages.has(l.page)) {
      for (let j=0;j<c.length;j++) if (c[j].length===1) wt[j]*=2;
    }
    let w = this.pick(c, wt);""")
    dest=folder/"end-double.mjs"
    dest.write_text(script,encoding="utf8")
    trial.node=trial.node.replace("./web/site/fake.js",dest.as_uri()).replace(
        "new Writer(T,params.seed);","new Writer(T,params.seed,params.option);")
    trial.options["Double"]={"extra":True}
    assert "new Writer(T,params.seed,params.option)" in trial.node


def summary(words):
    c=Counter(w for w in words if len(w)==1 and w.isalpha())
    return [len(words),sum(c.values()),c["s"],c["r"]]


def collect(path,allowed,slots):
    data={}
    for line in path.read_text(encoding="utf8").splitlines():
        page=line[1:].partition(".")[0]
        assert page in allowed
        row,=grid.read_page(page,line,{})
        if row["locus"] in slots:
            data[row["locus"]]=grid.words_of(row["body"],False)[-1]
    assert set(data)==set(slots)
    return summary(data.values())


def run(folder,odd,seeds,name):
    keys=[p for p in trial.maker.working()[0] if (86 if p=="fRos" else int(re.match(r"f(\d+)",p)[1]))%2==odd]
    slots={}
    for r in grid.read_voynich():
        if r["page"] not in keys or r["unit"]!="P" or r["sequence"] or r["hand"]!="1" or r["section"]!="H" or r["end"]:
            continue
        ws=grid.words_of(r["body"],False)
        if len(ws)>1:
            slots[r["locus"]]=ws[-1]
    aim=summary(slots.values())
    target=spread.original(folder,odd)
    instrument(folder,{l.partition('.')[0] for l in slots})
    jobs=[]
    for seed in seeds:
        for setting in ("Usual","Double"):
            path=folder/f"double-{seed}-{setting}.txt"
            if odd and setting=="Usual":
                path=split.filename(folder,"Usual",seed)
            jobs.append((keys,setting,seed,path))
    with ThreadPoolExecutor(3) as pool:
        for _ in pool.map(trial.make,[j for j in jobs if not odd or j[1]=="Double"]):
            pass
    rows=[["Manuscript","ZL",*aim,"-"]]
    prior={int(r["seed"]):float(r["previous"]) for r in grid.read_tsv(grid.ROOT/"meaning/maker-split.tsv")
           if r["version"]=="Usual"}
    with ProcessPoolExecutor(3) as pool:
        for job,values in zip(jobs,pool.map(d.measure,[(j[-1],odd) for j in jobs])):
            _,setting,seed,path=job
            loss=d.loss(values,target)
            if odd and setting=="Usual":
                assert abs(prior[seed]-loss)<.0000001
            rows.append([seed,setting,*collect(path,keys,slots),round(loss,6)])
    print(rows[0])
    a,b=rows[1::2],rows[2::2]
    for i in range(3,7):
        goal=rows[0][i] if i<6 else 0
        diffs=[abs(m[i]-goal)-abs(n[i]-goal) for m,n in zip(a,b)]
        print(i,mean(r[i] for r in a),mean(r[i] for r in b),sum(t>0 for t in diffs),sum(t<0 for t in diffs))
    assert any(m[3]!=n[3] for m,n in zip(a,b))
    with (grid.ROOT/"meaning"/(name+".tsv")).open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("seed setting lines single s r loss".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    run(Path(sys.argv[2]).resolve(),1,range(18400,18412),"end-double")
