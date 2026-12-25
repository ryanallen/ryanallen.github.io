"""Score first and middle words keeping two initial signs and sometimes the last.

    python tools/first-two.py sources/corpora SCRATCH
"""
from collections import defaultdict
import csv
import importlib
from pathlib import Path
import sys
import numpy as np
import grid
across=importlib.import_module("first-across")


def compare(score,target,spell,last,rng):
    observed=np.zeros(2)
    eligible=np.zeros(2,dtype=int)
    used=np.zeros(2,dtype=int)
    mean=np.zeros(2)
    moved=np.zeros((2,1000))
    for page in target.values():
        groups=defaultdict(list)
        for row in page:
            for i,w in enumerate(row):
                if w not in score:
                    continue
                s=spell(w)
                which=(i==0,len(row)>=3 and i==len(row)//2)
                groups[len(s),s[:2],s[-1] if last else ""].append((which,score[w]))
                eligible+=which
        for items in groups.values():
            if len(set(v for _,v in items))==1:
                continue
            values=np.array([v for _,v in items])
            for j in (0,1):
                h=sum(m[j] for m,_ in items)
                if h==0 or h==len(items):
                    continue
                used[j]+=h
                observed[j]+=sum(v for m,v in items if m[j])
                mean[j]+=h*values.mean()
                if h==1:
                    moved[j]+=rng.choice(values,size=1000)
                else:
                    idx=rng.random((1000,len(values))).argpartition(h-1,axis=1)[:,:h]
                    moved[j]+=values[idx].sum(axis=1)
    for j,label in enumerate(["Opening","Middle"]):
        out=[label,eligible[j],used[j]]
        if used[j]:
            out.extend(round(100*v/used[j],4) for v in (observed[j],mean[j],observed[j]-mean[j]))
            out.append(int(np.sum(moved[j]>=observed[j]-1e-8)))
        else:
            out.extend(["None"]*4)
        yield out


def main():
    rows=[]
    rng=np.random.default_rng(282)
    for tag,v,group,spell in across.texts(Path(sys.argv[2])):
        if v=="Split" and tag in ("RF","IT"):
            continue
        for i in (0,1):
            score=across.learn(group[i])
            direction=(["First to last","Last to first"] if spell is tuple else ["2 to 3","3 to 2"])[i]
            for last in (False,True):
                for r in compare(score,group[1-i],spell,last,rng):
                    row=[tag,v,direction,"Yes" if last else "No",*r]
                    rows.append(row)
                    if tag=="ZL":
                        print(*row,flush=True)
    for family in ["Usual B","Another usual B","German prose","German verse"]:
        for mode in ("No","Yes"):
            for kind in ("Opening","Middle"):
                sample=[r for r in rows if r[0]==family and r[3:5]==[mode,kind] and r[-2]!="None"]
                if sample:
                    print(family,mode,kind,len(sample),sum(r[-2]>0 for r in sample),sum(r[-1]<50 for r in sample),
                          round(np.median([r[-2] for r in sample]),3))
    with (grid.ROOT/"meaning/first-two.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("text book direction last position eligible used actual expected extra high".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
