"""Count repeats that actually pass through a chosen word on the line above.

    python tools/maker-overlap.py sources/corpora SCRATCH

Run maker-pair.py first. The browser program stays unchanged.
"""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import json
from pathlib import Path
import sys

pair=importlib.import_module("maker-pair")
trial=pair.trial
grid=trial.maker.grid


def instrument(folder):
    script=(trial.root/"web/site/fake.js").read_text(encoding="utf8")
    for a,b in [
        ("const w = t.ws[t.i];","(ws.history??=[]).push([ws.length,t.ws,t.i]); const w = t.ws[t.i];"),
        ("let w = this.pick(seen, wt).w, edited = false;",
         "const picked=this.pick(seen,wt); (ws.sources??=[]).push([i,picked.li,picked.i]); let w=picked.w, edited=false;")]:
        assert script.count(a)==1
        script=script.replace(a,b)
    dest=folder/"overlap.mjs"
    dest.write_text(script,encoding="utf8")
    trial.node=trial.node.replace("./web/site/fake.js",dest.as_uri()).replace(
        "const stats={","const stats={organ:[],").replace("for(const line of w.page(i)) {","""
        const generated=w.page(i);
        if(kind==='B') {
          const positions=new Map(generated.map((l,j)=>[l.ws,j]));
          stats.organ.push([key,generated.map((l,j)=>[l.locus,l.ws,[
             ...(l.ws.sources??[]).map(([z,r,t])=>[z,r,t,'word']),
             ...(l.ws.history??[]).map(([z,r,t])=>[z,positions.get(r)??-1,t,'memory'])]])]);
        }
        for(const line of generated) {""")


def line(k,locus,words):
    r,=grid.read_page(k,"<"+locus+"> "+".".join(words),{})
    if r["unit"]!="P" or r["sequence"]:
        return [],[]
    signs=tuple(trial.maker.edge.signs(r))
    ids=[(j,t) for j,w in enumerate(words) for t in range(len(trial.maker.edge.signs({"body":w})))]
    assert len(signs)==len(ids)
    return signs,ids


def matches(a,b):
    group=defaultdict(list)
    for x in range(1,len(a)-6):
        group[a[x:x+6]].append(x)
    for y in range(1,len(b)-6):
        for x in group[b[y:y+6]]:
            if min(x,y)>1 and a[x-1]==b[y-1]:
                continue
            yield x,y


def count(k,raw,scores):
    rows=[]
    for i,(locus,words,sources) in enumerate(raw):
        s,ids=line(k,locus,words)
        if s:
            rows.append((i,words,s,ids,sources))
    for (i,u,a,ai,_),(_,v,b,bi,sources) in zip(rows,rows[1:]):
        links={z:(t,why) for z,r,t,why in sources if r==i}
        for x,y in matches(a,b):
            flags=set()
            for offset in range(6):
                t,r=ai[x+offset]
                z,s=bi[y+offset]
                if z not in links:
                    continue
                src,why=links[z]
                if src==t:
                    flags.add("hit")
                    flags.add(why)
                    flags.add("same" if u[t]==v[z] else "changed")
                    if r==s:
                        flags.add("offset")
                if len(u)>1 and (src+1)%len(u)==t:
                    flags.add("shift")
                if len(u)>2 and (src+2)%len(u)==t:
                    flags.add("two")
            for name in (["all","aligned"] if abs(x-y)<=1 else ["all"]):
                scores[name]["runs"]+=1
                scores[name].update(flags)
                scores[name]["both"]+=int({"changed","same"}<=flags)


def run(job):
    folder,keys,row,num=job
    seed=int(row["seed"])
    path=folder/f"overlap-{seed}-{num}.txt"
    trial.make((keys,row["version"],seed,path))
    assert path.read_bytes()==(folder/f"pair-{seed}-{num}.txt").read_bytes()
    stats=json.loads(Path(str(path)+".json").read_text(encoding="utf8"))
    scores=defaultdict(Counter)
    for k,raw in stats["organ"]:
        count(k,raw,scores)
    assert scores["all"]["runs"]==int(row["repeats"]),(seed,scores,row)
    assert scores["aligned"]["runs"]==int(row["align"])
    return scores


fields="runs hit same changed both word memory offset shift two".split()


def main():
    folder=Path(sys.argv[2]).resolve()
    instrument(folder)
    use,_=trial.maker.working()
    with (trial.root/"meaning/maker-pair.tsv").open(encoding="utf8") as f:
        records=list(csv.DictReader(f,delimiter="\t"))
    jobs=[(folder,list(use),r,j%4) for j,r in enumerate(records)]
    totals=defaultdict(Counter)
    with ThreadPoolExecutor(3) as pool:
        for job,scores in zip(jobs,pool.map(run,jobs)):
            for kind,c in scores.items():
                totals[job[2]["version"],kind].update(c)
    rows=[[v,k,*[c[field] for field in fields]] for (v,k),c in totals.items()]
    print(*rows,sep="\n")
    with (trial.root/"meaning/maker-overlap.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow(["version","kind",*fields])
        w.writerows(rows)


if __name__=="__main__":
    main()
