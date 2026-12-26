"""Test a word preference with two warm-up pages before every measured page."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import grid
import importlib
import json
import numpy as np
import re
import subprocess

mid = importlib.import_module("writer-middle")
fav = mid.fav
base = fav.base


def layouts(keys):
    assert set(keys) <= set(base.meta)
    sample = {p:[] for p in keys}
    allowed = tuple(("<"+p+".").encode() for p in keys)
    with (base.path/"web_0.txt").open("rb") as fp:
        for raw in fp:
            if not raw.startswith(allowed):
                continue
            line = raw.decode().strip()
            page = line[1:].partition(".")[0]
            locus,body = line[1:].split(">",1)
            start,end = int("<%>" in body),int("<$>" in body)
            body = body.replace("<%>","").replace("<$>","").strip()
            leading = body.startswith("<->")
            body = body.removeprefix("<->")
            parts = re.split(r"(<->|\.)",body)
            assert all(w.isalpha() for w in parts[::2])
            gaps = ([0] if leading else []) + [i+1 for i,sep in enumerate(parts[1::2]) if sep=="<->"]
            sample[page].append([len(parts[::2]),start,end,gaps,locus])
    return sample


def leaf(key):
    return re.match(r"f[0-9]+",key)[0]


def prepare():
    data = next(iter(dict(fav.tables()).values()))
    plants = {p for p in base.meta if base.meta[p][:3]==("1","A","H")}
    sheet = {r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT)
             if r["set"]=="development" and r["page"] in plants}
    pages = layouts(plants)
    order = [p for p in pages if len(pages[p])>=6]
    order.sort(key=lambda k:base.meta[k][-1])
    targets = [i for i in range(2,len(order)) if order[i] not in base.use]
    assert leaf("f90r1")==leaf("f90v2")==leaf("f90v1")
    print(len(order),len(targets),len({leaf(order[i]) for i in targets}),flush=True)
    assert all(sum(l[0] for l in pages[order[i]])==len(base.words[order[i]]) for i in targets)
    data.update(pages=[[p,sheet[p],"A","1","herbal",p] for p in order],
                lines=[pages[p] for p in order])
    return data, targets

head,body = mid.node.split("const w = new Writer(T, seed);")
body = body.partition("const out={};")[0]
node = head+"""
const out={};
for (const at of T.targets) {
 const w=new Writer(T, seed + 1000*at);
 w.below(T.pages.length-2);
"""+body+"""
 w.page(at-2);
 w.page(at-1);
 out[T.pages[at][0]]=w.page(at).flatMap(line=>line.ws);
}
process.stdout.write(JSON.stringify(out));
"""


def generate(job):
    T, seed, rule = job
    raw=subprocess.run(["node","--no-warnings","--input-type=module","-e",node],
                       cwd=grid.ROOT,input=json.dumps(dict(T=T,seed=seed,version=rule)).encode(),
                       capture_output=True)
    if raw.returncode:
        raise RuntimeError(raw.stderr.decode()[-400:])
    out=json.loads(raw.stdout)
    assert all(len(ws)==len(base.words[p]) for p,ws in out.items())
    return out


def scores(pages):
    ids={}
    names=list(pages)
    ps=[base.fill.profile(np.array([[ids.setdefault(w,len(ids)) for w in ws]]),
                          sum(map(len,pages.values()))).toarray()[0] for ws in pages.values()]
    a=np.stack(ps)
    shared=a@a.T
    leaves=np.array([leaf(k) for k in names])
    def compare(keep):
        return shared[keep[:,None]&keep[None,:]&(leaves[:,None]!=leaves[None,:])].mean()
    counts=Counter(w for ws in pages.values() for w in ws)
    n=sum(counts.values())
    same=sum(x==y for ws in pages.values() for x,y in zip(ws,ws[1:]))
    total=(1-np.prod(1-a,axis=0)).sum()
    return np.array([35-a.sum(axis=1).mean(),compare(leaves!=""),total,100*max(counts.values())/n,
                     100*same/(n-len(names)),sum(len(w)*v for w,v in counts.items())/n,
                     *[compare(leaves!=l) for l in sorted(set(leaves))]])


def main():
    T,target=prepare()
    T["targets"]=target
    names=[T["pages"][i][0] for i in target]
    real=scores({p:base.words[p] for p in names})
    rules=["Usual","Double","Double random"]
    jobs=[(T,k,r) for k in range(51200,51220) for r in rules]
    data=[["Book",0,*real]]
    with ThreadPoolExecutor(3) as pool:
        for (_,seed,rule),pages in zip(jobs,pool.map(generate,jobs)):
            assert list(pages)==names
            data.append([rule,seed,*scores(pages)])
    print("Book",real[:6].round(4))
    means=[]
    for rule in rules:
        v=np.array([row[2:] for row in data if row[0]==rule])
        means.append(v.mean(axis=0))
        print(rule,means[-1][:6].round(4))
    err=abs(np.stack(means)-real)
    print("Closer after leaving out one leaf",(err[1,6:]<err[0,6:]).sum())
    with (grid.ROOT/"meaning/writer-other.tsv").open("w",encoding="utf8",newline="") as out:
        wr=csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed repeats shared types top same length".split()+sorted(set(map(leaf,names))))
        print(sorted(set(map(leaf,names))))
        for row in data:
            wr.writerow(row[:2]+[round(float(x),6) for x in row[2:]])


if __name__=="__main__":
    main()
