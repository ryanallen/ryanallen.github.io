"""What follows herba in the paragraphs of the Alchemical Herbal?

    python tools/herba-pairs.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
from math import prod
import random
import re

herb = importlib.import_module("labels-herbal")
grid = herb.grid


def bodies():
    paragraphs = defaultdict(list)
    for line in (grid.CONTROLS/"alchemical-herbal-ponzi.src").read_text(encoding="utf8").splitlines():
        if line.startswith("@section 2"):
            n = int(re.search(r"\{h(\d+)\}",line)[1])
        elif line.startswith("@section 3"):
            in_body = "{tt}" not in line
        elif line.startswith("  ") and in_body:
            # Keep single letters so an intervening word cannot manufacture a neighbor.
            paragraphs[n].extend(re.findall("[a-z]+",re.sub(r"\{.*?\}"," ",line).lower()))
    return {n:words for n,words in paragraphs.items() if words}


def main():
    text = bodies()
    names = {n:name for n,name,_ in herb.chapters()}
    assert set(text)==set(names)
    following = defaultdict(list)
    tests = []
    for n,words in text.items():
        for i,w in enumerate(words):
            if w!="herba":
                continue
            after = words[i+1] if i+1<len(words) else "(end)"
            following[after].append(n)
        if herb.has(names[n],words):
            assert len(names[n])==1 and words.count(names[n][0])==1
            word = names[n][0]
            i = words.index(word)
            if i and words[i-1]=="herba":
                tests.append((n,len(words),words.count("herba")))
    assert len(tests)==4
    print("positions",tests,"all four",prod(k/size for n,size,k in tests))
    print("herba",sum(map(len,following.values())),"different",len(following))
    rng = random.Random(227)
    for paired in (False,True):
        hits = 0
        for _ in range(1000):
            allfour = True
            for n,_,_ in tests:
                w = names[n][0]
                items = list(text[n])
                i = items.index(w)
                if paired:
                    items[i-1:i+1] = ["herba "+w]
                rng.shuffle(items)
                allfour &= (
                    (" herba "+w+" ") in (" "+" ".join(items)+" "))
            hits += allfour
        print("keep pairs",paired,hits)
    rows = []
    for word,ids in sorted(following.items(),key=lambda v:(-len(v[1]),v[0])):
        matches = [n for n in ids if names[n]==[word]]
        rows.append([word,len(ids),len(set(ids)),len(matches),", ".join(map(str,sorted(set(ids))))])
    with (grid.ROOT/"meaning/herba-pairs.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("word count entries exact numbers".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
