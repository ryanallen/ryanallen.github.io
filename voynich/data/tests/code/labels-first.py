"""Are labels that occur on their own page especially common on paragraph openings?

    python tools/labels-first.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
import importlib
from math import prod
import random

near = importlib.import_module("labels-near")
grid = near.grid


def cases():
    groups,words,labels = near.sample()
    keep = {p:labels[p]&set(words[p]) for pages in groups.values() for p in pages if labels[p]&set(words[p])}
    paras = defaultdict(list)
    for l in grid.read_voynich():
        p = l["page"]
        if p in keep and l["unit"]=="P" and not l["sequence"]:
            if l["start"]:
                paras[p].append([])
            paras[p][-1].append(grid.words_of(l["body"],False))
    assert sum(map(len,keep.values()))==17
    return paras,keep


def score(paras,keep):
    # Each label takes one bit. Pick one line per paragraph, counting each label once per page.
    dist = Counter({0:1})
    actual = 0
    for p,labels in keep.items():
        bits = {w:1<<i for i,w in enumerate(sorted(labels))}
        mask = 0
        counts = Counter({0:1})
        for para in paras[p]:
            lines = [sum(bits.get(w,0) for w in set(words)) for words in para]
            mask |= lines[0]
            step = Counter()
            for m,n in counts.items():
                for line in lines:
                    step[m|line] += n
            counts = step
        actual += mask.bit_count()
        nextdist = Counter()
        for k,v in dist.items():
            for m,n in counts.items():
                nextdist[k+m.bit_count()] += v*n
        dist = nextdist
    total = sum(dist.values())
    assert total==prod(len(para) for p in keep for para in paras[p])
    return actual,sum(k*v for k,v in dist.items())/total,sum(v for k,v in dist.items() if k>=actual)/total


def mix(paras,rng):
    result = {}
    for p,paras_here in paras.items():
        words = [w for para in paras_here for line in para for w in line]
        rng.shuffle(words)
        result[p] = [[[words.pop() for _ in line] for line in para] for para in paras_here]
        assert not words
    return result


def main():
    paras,allwords = cases()
    rng = random.Random(215)
    safe = {r["line"].split(".")[0]:set() for r in grid.read_tsv(grid.ROOT/"meaning/labels-readers.tsv")}
    for r in grid.read_tsv(grid.ROOT/"meaning/labels-readers.tsv"):
        if r["original"]==r["rf"] and r["rfmatch"]=="Yes":
            safe[r["line"].split(".")[0]].add(r["original"])
    rows = []
    for desc,labels in [("All",allwords),("Leave out two",{p:v-{"opcheor","sheol"} for p,v in allwords.items()}),
                        ("All three copies",safe)]:
        n = sum(map(len,labels.values()))
        got,expected,tail = score(paras,labels)
        rng.seed(215)
        scores = [score(mix(paras,rng),labels)[0] for i in range(2000)]
        rows.append([desc,n,got,f"{expected:.3f}",f"{100*tail:.3f}",f"{sum(scores)/len(scores):.3f}",
                     sum(x>=got for x in scores)])
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/labels-first.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("type labels hits lines percent words tied".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
