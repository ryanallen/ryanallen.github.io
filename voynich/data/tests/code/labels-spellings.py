"""Locate the spelling differences at two selected patches on f84v.

    python tools/labels-spellings.py sources/corpora
"""
import csv
import grid
import importlib
from functools import lru_cache
from itertools import permutations
from rapidfuzz.distance.Levenshtein import distance

patches=importlib.import_module("labels-patches")


@lru_cache(None)
def high(matrix,score):
    return sum(sum(matrix[i][j] for i,j in zip(order,order[1:]))>=score
               for order in permutations(range(9)))


def check(words):
    assert len(words)==9
    gaps=[distance(a,b) for a,b in zip(words,words[1:])]
    links=tuple(tuple(int(distance(a,b)==1) for b in words) for a in words)
    score=gaps.count(1)
    return [" ".join("".join(w) for w in words)," ".join(map(str,gaps)),score,high(links,score)]


def main():
    places={}
    for name,pages in patches.sample():
        def line(i):
            return [w for block in pages["f84v"] for k,j,w in block if k==i]
        places[name]=[line(7)[-5:]+line(8)[:4],line(14)[1:10],line(14)[2:11]]
    rows=[]
    for idx,label in enumerate(["7 into 8","14 word 2","14 word 3"]):
        for name,windows in places.items():
            words=windows[idx]
            base=check(words)
            print(name,label,*base)
            rows.append([label,name,"Original","-",*base])
            for other,examples in places.items():
                for i,w in enumerate(examples[idx]):
                    if w==words[i]:
                        continue
                    trial=check(words[:i]+[w]+words[i+1:])
                    rows.append([label,name,other,i+1,*trial])
                    if trial[2]!=base[2]:
                        print(other,i+1,"".join(w),trial[2])
    with (grid.ROOT/"meaning/labels-spellings.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("place copy donor position words gaps score high".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
