"""Do the same two copies diverge from the first at the very same endings?

    python tools/rs-same.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import random
from statistics import mean
import grid

rs = importlib.import_module("rs-endings")


def compare(original,others,unit,strict):
    blocks = defaultdict(list)
    for k,r in original.items():
        if r["unit"]!=unit or any(k not in d or d[k]["unit"]!=unit for d in others):
            continue
        lines = [grid.words_of(row["body"],False) for row in [r,*[d[k] for d in others]]]
        if len(set(map(len,lines)))!=1 or (unit=="L" and len(lines[0])!=1):
            continue
        words = list(zip(*lines))
        for i,triple in enumerate(words):
            if not all(w.isalpha() and len(w)>1 and w[-1] in "rs" for w in triple):
                continue
            if len({w[:-1] for w in triple})!=1:
                continue
            if strict and any(len(set(words[j]))!=1 for j in (i-1,i+1) if 0<=j<len(words)):
                continue
            a,b,c = triple
            blocks[r["page"],a[-1]].append((a!=b,a!=c))
    return blocks


def run(kind,blocks,rng):
    trials = [0]*10000
    total = it = rf = both = 0
    for items in blocks.values():
        n = len(items)
        b = sum(x for x,y in items)
        c = sum(y for x,y in items)
        total += n
        it += b
        rf += c
        both += sum(x and y for x,y in items)
        if b and c:
            for i in range(len(trials)):
                trials[i] += sum(j<b for j in rng.sample(range(n),c))
    return [kind,total,it,rf,both,f"{mean(trials):.4f}",sum(t>=both for t in trials)]


def main():
    keys = rs.readers.t.DEV
    lines = {r["locus"]:r for r in grid.read_voynich() if r["page"] in keys and not r["sequence"]}
    others = [{r["locus"]:r for r in rs.readers.read(f,keys)} for f in ("IT2a-n.txt","RF1b-e.txt")]
    rng = random.Random(231)
    data = []
    for tag,unit,strict in [("Labels","L",False),("Paragraphs","P",False),("Neighbors agree","P",True)]:
        blocks = compare(lines,others,unit,strict)
        for end in ("r","s","rs"):
            part = {k:v for k,v in blocks.items() if k[1] in end}
            data.append(run(tag+" "+end,part,rng))
    print(*data,sep="\n")
    with (grid.ROOT/"meaning/rs-same.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("where count it rf both random high".split())
        w.writerows(data)


if __name__=="__main__":
    main()
