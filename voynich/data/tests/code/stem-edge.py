"""Grade plant strokes at the inside edge of the measured word boxes.

python tools/stem-edge.py sources/corpora [--view SCRATCH_DIRECTORY]
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
import numpy as np
from pathlib import Path
from PIL import Image
import random
import sys

ink=importlib.import_module("stem-ink")
stems=ink.stems


def eligible():
    sheets,lines,plain,scores=ink.spans()
    marked=defaultdict(set)
    sample=[]
    for (p,l,k,x,y,gap,n),m in zip(stems.cards(),stems.marks):
        marked[l].update([k,k+1])
        if m=="s" and 1<k<n-1 and p!="f53r":
            sample.append((p,l,k,n))

    def value(l,k):
        left=[scores[l,i] for i in range(2,lines[l][1])
              if i not in (k,k+1) and i not in marked[l] and (l,i) in scores]
        if left and (l,k+1) in scores:
            return scores[l,k+1]-np.mean(left,axis=0)

    data=[]
    rng=random.Random(530)
    for p,l,k,n in sample:
        obs=value(l,k)
        if obs is None:
            continue
        opts=[t for t in plain[n] if sheets[lines[t][0]]!=sheets[p] and value(t,k) is not None]
        if not opts:
            continue
        ref=np.mean([value(t,k) for t in opts],axis=0)
        t=rng.choice(opts)
        data.extend([(p,l,k+1,"Stem",obs-ref),(lines[t][0],t,k+1,"Clear",value(t,k)-ref)])
    assert len(data)==94
    rng.shuffle(data)
    return data


def view(data,root):
    assert grid.ROOT.resolve() not in root.resolve().parents and root.resolve()!=grid.ROOT.resolve()
    for p in sorted(set(r[0] for r in data)):
        with Image.open(stems.photo(p)[0]) as im:
            for j,(q,l,n,_,_) in enumerate(data,1):
                if q!=p:
                    continue
                x,y,u,v=map(int,stems.boxes[l,n][2:6])
                im.crop((x,y,min(x+100,u),v)).save(root/f"inside-{j}.png")
    for b in range(3):
        html=["<style>body{margin:0;display:grid;grid-template-columns:repeat(8,174px);font:14px Arial}div{text-align:center;height:241px}img{display:block;margin:auto;max-width:161px;max-height:218px;width:155px;object-fit:contain}</style>"]
        for j in range(1+b*32,min(95,33+b*32)):
            html.append(f'<div>{j}<img src="inside-{j}.png"></div>')
        (root/f"inside-{b}.html").write_text("".join(html),encoding="utf8")

marks="ccpccccx ccpccccp cpcccccc cccccccx cccxcccc cccccccx cccccccc xpcccccc cccccccp cccccccc ppcxcccc cccccc".replace(" ","")


def results(data):
    assert len(marks)==len(data)
    print(Counter((kind,m) for (_,_,_,kind,_),m in zip(data,marks)))
    rng=np.random.default_rng(530)
    for group in ("Stem","Clear"):
        for rule in ("All","Clear only"):
            pages=defaultdict(list)
            for (p,l,j,kind,delta),m in zip(data,marks):
                if kind==group and (rule=="All" or m=="c"):
                    pages[p].append(delta)
            means=np.array([np.mean(vals,axis=0) for vals in pages.values()])
            values=means.mean(axis=0)
            flips=rng.choice([-1,1],size=(10000,len(means)))@means/len(means)
            if group=="Stem" and rule=="All":
                assert np.allclose(values,[4.02187,3.40823,4.13075,4.20796,2.9555],atol=.00001)
            for j,label in enumerate(ink.labels):
                yield [group,rule,label,sum(map(len,pages.values())),len(pages),sum(means[:,j]>0),
                       round(float(values[j]),5),sum(abs(flips[:,j])>=abs(values[j])-1e-8)]


if __name__=="__main__":
    data=eligible()
    if "--view" in sys.argv:
        view(data,Path(sys.argv[sys.argv.index("--view")+1]))
        sys.exit()
    rows=list(results(data))
    with (grid.ROOT/"meaning/stem-edge.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group rule measure words pages wider extra either".split())
        w.writerows(rows)
    for row in rows:
        print(*row)
