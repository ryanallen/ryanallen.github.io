"""Change six gaps in one fake bath page and compare the two sides separately."""
import csv
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import grid
import importlib
import json
import numpy as np
import random
import subprocess

gaps=importlib.import_module("bath-gaps")
bath=gaps.bath
sheets=bath.sheets
M=bath.labels.index("M2")
left=sheets[M][1]
assert left=="f76v"


def move(rows,rng,rule):
    spots=[(i, n-pos) for i,(n,_,_,marks,_) in enumerate(rows) for pos in marks]
    assert sorted(d for _,d in spots)==[1,2,2,2,2,2]
    if rule=="Original":
        return
    for row in rows:
        row[3]=[]
    if rule=="Closed":
        return
    if rule=="Shuffle lines":
        choices=[i for i,row in enumerate(rows) if row[0]>2]
        spots=list(zip(rng.sample(choices,6),[d for _,d in spots]))
    for i,d in spots:
        n=rows[i][0]
        rows[i][3]=[n-d if rule=="Shuffle lines" else rng.randrange(1,n)]


def job(args):
    T,seed,rule,whole=args
    lines=deepcopy(T["lines"])
    move(lines[[p[0] for p in T["pages"]].index(left)],random.Random(seed),rule)
    params=dict(T=dict(T,lines=lines),seed=seed,flat=False,clear=False)
    r=subprocess.check_output(["node","--no-warnings","--input-type=module","-e",bath.node],
                              cwd=grid.ROOT,input=json.dumps(params).encode())
    pages=json.loads(r)
    assert all(len(bath.base.words[k])==len(v) for k,v in pages.items())
    score=bath.base.scores([sheets[M]],pages,None,1)
    inside=score[0]+score[1]/2
    outside=score[0]-score[1]/2
    rest=np.delete(bath.measure(pages),M) if whole else ["-"]*3
    return ["Four" if whole else "One",seed,rule,inside,outside,score[1],*rest]


def main():
    T=dict(bath.fav.tables())["Baths"]
    layout=gaps.other.layouts(bath.keys)
    data=[]
    with ThreadPoolExecutor(3) as pool:
        for whole in [False,True]:
            ps=[p for p in T["pages"] if whole or p[0] in sheets[M]]
            t=dict(T,pages=ps,lines=[layout[p[0]] for p in ps])
            rules=["Closed","Original"] if whole else ["Closed","Original","Shuffle spots","Shuffle lines"]
            jobs=[(t,51500+10007*i,r,whole) for i in (range(40,60) if whole else range(40)) for r in rules]
            vals=list(pool.map(job,jobs))
            data.extend(vals)
            a=np.array([v[3:] if whole else v[3:6] for v in vals]).reshape(-1,len(rules),6 if whole else 3)
            print(whole,a.mean(axis=0).round(4),flush=True)
            print("Below closed", (a<a[:,:1]).sum(axis=0),flush=True)
    with (grid.ROOT/"meaning/bath-six.tsv").open("w",encoding="utf8",newline="") as out:
        wr=csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("sheets seed rule inside outside lead first fourth fifth".split())
        for row in data:
            wr.writerow(row[:3]+[round(float(x),6) if x!="-" else x for x in row[3:]])


if __name__=="__main__":
    main()
