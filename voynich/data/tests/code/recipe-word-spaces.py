"""Fit the number of joined words on one stretch and score another."""
import importlib
import sys
import csv
import numpy as np
import grid
import texts_all

eight = importlib.import_module("recipe-word-eight")


def pieces(ws,draw,rate):
    i = 0
    for d in draw:
        n = 1+int(d<rate)
        yield "".join(ws[i:i+n])
        i += n


def rows(folder):
    for name,pages in texts_all.bible(folder).items():
        words = [w for p in pages for line in p for w in line]
        if len(words)<9600:
            continue
        rng = np.random.default_rng(840)
        draw,fresh = rng.integers(100,size=(2,2400))
        order = rng.permutation(2400)
        train = {p:len(set(pieces(words[:4800],draw,p))) for p in range(0,101,5)}
        best = min(train,key=lambda p:abs(train[p]-1123))
        for kind,rate in (("Plain",0),("Joined",best),("Mixed",best)):
            ws = list(pieces(words[4800:9600],fresh,rate))
            if kind=="Mixed":
                ws = [ws[i] for i in order]
            scores = eight.test([ws[k:k+40] for k in range(0,2400,40)])
            match = abs(scores[0]-1123)<=0.05*1123 and 20<=scores[1]<=31
            yield [name.removeprefix("Bible, "),kind,rate,train[rate],int(match),*scores]


if __name__=="__main__":
    data = list(rows(sys.argv[1]))
    with (grid.ROOT/"meaning/recipe-word-spaces.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source part rate before close types choices pairs matches expected extra mixes".split())
        wr.writerows(data)
    for kind in ("Plain","Joined","Mixed"):
        sub = [r for r in data if r[1]==kind]
        keep = [r for r in sub if r[4]]
        paired = [r for r in sub if any(q[0]==r[0] and q[1]=="Joined" and q[4] for q in data)]
        for name,group in (("all",sub),("close",keep),("same books",paired)):
            print(kind,name,len(group),sum(r[-2]<=0.49444 for r in group),sum(r[-1]<=24 for r in group))
        for r in sorted(keep,key=lambda r:r[-2])[:3]:
            print(*r)
