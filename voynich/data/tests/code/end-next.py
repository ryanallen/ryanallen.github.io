"""Check the line following a one-letter word on the plant pages in hand one.

    python tools/end-next.py sources/corpora SCRATCH

Use the same scratch folder as end-write.py. Skip breaks with a missing line number.
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from pathlib import Path
import re
from statistics import mean
import sys

double=importlib.import_module("end-double")
edge=importlib.import_module("stack-boxes").edge


def wordlist(path,allowed):
    for line in path.read_text(encoding="utf8").splitlines():
        page=line[1:].partition(".")[0]
        assert page in allowed
        row,=grid.read_page(page,line,{})
        yield row["locus"],grid.words_of(row["body"],False)


def single(word):
    return len(word)==1 and word.isalpha()


def compare(pairs,data):
    by=defaultdict(list)
    rows=[]
    for p,l,n in pairs:
        last=data[l][-1]
        first=data[n][0]
        by[p].append(len(rows))
        rows.append((single(last),edge.signs({"body":first})[0],single(first)))
    marks=sorted({s for _,s,_ in rows})
    selected=np.array([a for a,b,c in rows])
    count=int(selected.sum())
    codes=np.array([marks.index(b) for a,b,c in rows])
    design=np.eye(len(marks),dtype=int)[codes]
    expected=np.zeros(len(marks))
    shuffled=np.zeros((1999,len(marks)),dtype=int)
    rng=np.random.default_rng(317)
    for v in by.values():
        n=int(selected[v].sum())
        if not n:
            continue
        expected+=n*design[v].mean(axis=0)
        inds=np.argsort(rng.random((len(shuffled),len(v))),axis=1)[:,:n]
        shuffled+=design[v][inds].sum(axis=1)
    actual=design[selected].sum(axis=0)
    diff=sum(abs(actual-expected))/2
    scores=abs(shuffled-expected).sum(axis=1)/2
    result=[len(rows),count,sum(c for a,b,c in rows),sum(a and c for a,b,c in rows),
            round(diff,4),round(scores.mean(),4),int(sum(scores>=diff-1e-8))]
    details=[(s,int(a),int(b-a),round(e,4)) for s,a,b,e in zip(marks,actual,design.sum(axis=0),expected)]
    assert sum(d[1] for d in details)==count
    return result,details


def main():
    folder=Path(sys.argv[2])
    raw=double.trial.maker.working()[0]
    pages=defaultdict(list)
    words={}
    for r in grid.read_voynich():
        if r["page"] in raw and r["unit"]=="P" and not r["sequence"] and r["hand"]=="1" and r["section"]=="H":
            pages[r["page"]].append(r)
            words[r["locus"]]=grid.words_of(r["body"],False)
    output=[]
    for label,odd in (("Odd",1),("Even",0)):
        allowed={p for p in raw if (86 if p=="fRos" else int(re.match(r"f(\d+)",p)[1]))%2==odd}
        pairs=[]
        skips=0
        for page,lines in sorted(pages.items()):
            if page not in allowed:
                continue
            for i,r in enumerate(lines):
                l=r["locus"]
                if not r["end"] and len(words[l])>1:
                    nxt=lines[i+1]
                    assert not nxt["start"]
                    n=nxt["locus"]
                    if int(n.split(".")[1])-int(l.split(".")[1])!=1:
                        skips+=1
                        continue
                    pairs.append((page,l,n))
        previous=[r for r in grid.read_tsv(grid.ROOT/"meaning/end-write.tsv") if r["leaves"]==label]
        assert len(pairs)+skips==int(previous[0]["lines"])
        trials=defaultdict(list)
        for row in [None]+previous:
            if row is None:
                writer,seed,data="Manuscript","ZL",words
            else:
                seed,writer=int(row["seed"]),row["setting"]
                path=folder/f"double-{seed}-{writer}.txt"
                if odd and writer=="Usual":
                    path=double.split.filename(folder,"Usual",seed)
                if writer=="Just s":
                    path=folder/f"end-s-only-{seed}.txt"
                data=dict(wordlist(path,allowed))
            result,details=compare(pairs,data)
            trials[writer].append(result)
            output.append([label,writer,seed,"All",*result,"-","-","-"])
            for sign,a,b,e in details:
                output.append([label,writer,seed,sign,*(["-"]*7),a,b,e])
            if row is None:
                print(label,skips,result,[t for t in details if t[1]])
        target=trials["Manuscript"][0][2]
        for writer,group in trials.items():
            print(writer,[round(mean(x),3) for x in zip(*group)],"low",sum(r[-1]<100 for r in group))
            diffs=[abs(a[2]-target)-abs(b[2]-target) for a,b in zip(trials["Usual"],group)]
            print("starts",sum(x>0 for x in diffs),sum(x<0 for x in diffs))
    with (grid.ROOT/"meaning/end-next.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("leaves writer seed sign lines endings starts both distance expected high after other chance".split())
        w.writerows(output)
    print(len(output))


if __name__=="__main__":
    main()
