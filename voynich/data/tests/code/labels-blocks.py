"""Keep the words in each label entry together when mixing their order.

    python tools/labels-blocks.py sources/corpora
"""
from collections import Counter
import csv
import grid
import importlib
from itertools import permutations,product
import random
from rapidfuzz.distance.Levenshtein import distance

pool=importlib.import_module("labels-pool")


def main():
    labels=pool.examine()
    blocks=[]
    for i in sorted(labels):
        if not blocks or blocks[-1][-1]!=i-1:
            blocks.append([])
        blocks[-1].append(i)
    blocks=[b for b in blocks if len(b)>=7]
    print(blocks)
    inside={k:sum(distance(a,b)<=1 for a,b in zip(ws,ws[1:])) for k,ws in labels.items()}
    between={(a,b):int(distance(labels[a][-1],labels[b][0])<=1) for a,b in product(labels,repeat=2)}
    def score(win):
        return sum(inside[k] for k in win)+sum(between[a,b] for a,b in zip(win,win[1:]))
    def windows(b):
        for i in range(len(b)-6):
            yield b[i:i+7]
    rows=[]
    def compare(label,win,orders):
        actual=score(win)
        hist=Counter(score(o) for o in orders)
        high=sum(n for s,n in hist.items() if s>=actual)
        n=sum(hist.values())
        return [label,win[0],win[-1],actual,n,high,round(100*high/n,4)]
    for b in blocks:
        for win in windows(b):
            rows.append(compare("Seven entries",win,permutations(win)))
    assert len(rows)==15 and win==list(range(50,57))
    groups=product(permutations(win[:3]),permutations(win[3:]))
    rows.append(compare("Three then four",win,(a+b for a,b in groups)))
    rows.append(compare("No lol then olol",win,(o for o in permutations(win) if o.index(52)!=o.index(51)+1)))
    rows.append(compare("Keep lol before olol",win,(o for o in permutations(win) if o.index(52)==o.index(51)+1)))
    rng=random.Random(331)
    actual=max(row[3] for row in rows[:15])
    hist=Counter()
    for _ in range(20000):
        hist[max(score(w) for block in blocks for w in windows(rng.sample(block,len(block))))]+=1
    high=sum(n for s,n in hist.items() if s>=actual)
    rows.append(["Best on page","-","-",actual,20000,high,round(high/200,4)])
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/labels-blocks.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("rule start end near tries high percent".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
