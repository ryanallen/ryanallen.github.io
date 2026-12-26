"""Measure doubles on a word's first appearance on a page or a later one."""
from collections import Counter,defaultdict
from statistics import mean
import csv
import importlib
import random
import grid

switch = importlib.import_module("recipe-word-switch")
trial = switch.trial


def measure(pages):
    present = Counter(w for lines in pages.values() for w in {u for ws in lines for u in ws})
    counts = defaultdict(Counter)
    for lines in pages.values():
        seen = set()
        for ws in lines:
            for i,w in enumerate(ws):
                group = "Later" if w in seen else "Shared" if present[w]>1 else "Here"
                if i+1<len(ws):
                    counts[group]["uses"] += 1
                    if ws[i+1]==w:
                        counts[group]["hits"] += 1
                seen.add(w)
    return counts


def mix(pages,rng):
    out = {}
    for p,lines in pages.items():
        out[p] = []
        for ws in lines:
            groups = defaultdict(list)
            for i in range(1,len(ws)):
                groups[ws[i-1].endswith("y"),ws[i].endswith("y")].append(i)
            new = list(ws)
            for positions in groups.values():
                values = [ws[i] for i in positions]
                rng.shuffle(values)
                for i,w in zip(positions,values):
                    new[i] = w
            out[p].append(new)
    return out


def rows():
    try:
        for mode,js in (("Usual",switch.base),("Favor",switch.option)):
            trial.made.code = js
            for src,num,pages in trial.samples(range(851000,853400,100)):
                if not num and mode=="Favor":
                    continue
                rng = random.Random(847)
                real = measure(pages)
                mixed = [measure(mix(pages,rng)) for _ in range(99 if num else 999)]
                for group in ("Here","Shared","Later"):
                    uses,hits = real[group]["uses"],real[group]["hits"]
                    other = [m[group]["hits"] for m in mixed]
                    yield [mode if num else src,num,group,uses,hits,round(1000*hits/uses,5),
                           round(mean(other),4),sum(k>=hits for k in other),len(other)]
    finally:
        trial.made.code = switch.base


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/recipe-word-first.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run group uses hits rate expected high mixes".split())
        wr.writerows(data)
    for r in data[:9]:
        print(*r)
    for mode in ("Usual","Favor"):
        for group in ("Here","Shared","Later"):
            sub = [r for r in data if r[0]==mode and r[2]==group]
            print(mode,group,[round(mean(r[k] for r in sub),3) for k in (3,4,5,6)],
                  sum(r[5]>=data[("Here","Shared","Later").index(group)][5] for r in sub))
