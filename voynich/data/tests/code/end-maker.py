"""Count short endings offered, chosen and closed in the site's ordinary odd books.

    python tools/end-maker.py sources/corpora SCRATCH

Requires the twelve ordinary books of maker-split.py.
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

split=importlib.import_module("maker-split")
trial=split.trial


def instrument(folder):
    script=(grid.ROOT/"web/site/fake.js").read_text(encoding="utf8")
    for a,b in [
        ("this.row = li;","this.row = li; this.offered=[];"),
        ("let w = this.pick(c, wt);","if(end) this.offered=c.slice(); let w = this.pick(c, wt);"),
        ("if (pe === 1) ws[n - 1]","const before=last(ws); if (pe === 1) ws[n - 1]"),
        ("out.push({ ws, gaps:","out.push({ before,offered:this.offered,ws, gaps:")]:
        assert script.count(a)==1
        script=script.replace(a,b)
    dest=folder/"end-maker.mjs"
    dest.write_text(script,encoding="utf8")
    trial.node=trial.node.replace("./web/site/fake.js",dest.as_uri()).replace(
        "let output=","const records=[];let output=").replace(
        "for(const line of w.page(i)) {","""for(const line of w.page(i)) {
        records.push([key,line.locus,line.end,line.offered,line.before,line.ws.at(-1)]);""")
    trial.node+="\nfs.writeFileSync(params.out+'.json',JSON.stringify(records));"


def rowkey(meta,p,end):
    if meta[p]["section"]=="H" and meta[p]["hand"] in ("1","2"):
        return "Plants "+meta[p]["hand"],int(end)
    return "Other",int(end)


def one(seed,folder,keys,meta,base):
    path=folder/f"end-track-{seed}.txt"
    trial.make((keys,"Usual",seed,path))
    assert path.read_bytes()==split.filename(folder,"Usual",seed).read_bytes()
    stats=defaultdict(Counter)
    records=json.loads(Path(str(path)+".json").read_text(encoding="utf8"))
    seen=set()
    for p,locus,end,choices,before,after in records:
        loc=locus.partition(",")[0]
        if loc not in base:
            continue
        assert loc not in seen and bool(end)==base[loc][1]
        seen.add(loc)
        c=stats[rowkey(meta,p,end)]
        c["lines"]+=1
        c["actual"]+=len(base[loc][0])==1 and base[loc][0].isalpha()
        c["invent"]+=bool(choices)
        c["total"]+=len(choices)
        c["short"]+=sum(len(w)==1 for w in choices)
        c["offered"]+=any(len(w)==1 for w in choices)
        c["chosen"]+=bool(choices) and len(before)==1
        c["before"]+=len(before)==1
        c["lost"]+=len(before)==1 and len(after)>1
        c["gained"]+=len(before)>1 and len(after)==1
        c["after"]+=len(after)==1
        c["s"]+=after=="s"
    assert seen==set(base),(len(seen),len(base),list(set(base)-seen)[:3])
    rows=[]
    for (group,closes),c in sorted(stats.items()):
        assert c["before"]+c["gained"]-c["lost"]==c["after"]
        rows.append([seed,group,"End" if closes else "Continues",*[c[k] for k in fields]])
    return rows


fields="lines actual invent total short offered chosen before lost gained after s".split()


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
            words=grid.words_of(r["body"],False)
            if words:
                base[r["locus"]]=(words[-1],r["end"])
    rows=[]
    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(lambda s:one(s,folder,keys,meta,base),range(18400,18412)):
            rows.extend(batch)
    print(fields)
    for g in ("Plants 1","Plants 2","Other"):
        for k in ("Continues","End"):
            block=[r for r in rows if r[1:3]==[g,k]]
            print(g,k,len(block),[sum(col) for col in zip(*(r[3:] for r in block))])
    with (grid.ROOT/"meaning/end-maker.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow(["book","pages","kind",*fields])
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
