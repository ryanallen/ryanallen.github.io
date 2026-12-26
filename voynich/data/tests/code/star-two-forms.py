"""Check the two literal reference spellings on the lines selected in ZL."""
from collections import Counter
import csv
import importlib
from itertools import combinations

import grid

previous = importlib.import_module("star-preceding")
plain = previous.target
numbered = "che@152y"


def tally(items):
    n = sum(r[3] for r in items)
    pages = Counter(r[0] for r in items if r[3])
    score = sum(r[1]==plain and r[3] for r in items)
    total = fixed = hit = kept = 0
    for picked in combinations(items,n):
        good = sum(r[1]==plain for r in picked)>=score
        total += 1
        hit += good
        if Counter(r[0] for r in picked)==pages:
            fixed += 1
            kept += good
    return total,hit,fixed,kept


def rows():
    data = {(k,s):lines for k,s,lines in previous.full()}
    reference = data["RF","Closed"]
    sites = [r for r in previous.possible(data["ZL","Closed"]) if r[2]==plain]
    assert len(sites)==14
    items = []
    for line,i,u,state in sites:
        words = reference[line]
        matches = [(j,x,y) for j,(x,y) in enumerate(zip(words,words[1:]))
                   if x in (plain,numbered) and y in ("qokeey","qokee@222")]
        assert len(matches)==1,(line,matches)
        j,x,y = matches[0]
        counts = Counter(v for l,a in reference.items() if l.split(".")[0]==line.split(".")[0] and l!=line for v in a)
        items.append((line.split(".")[0],x,y,int(state=="Double"),line,j+1,counts[plain],counts[numbered]))
    for mode,subset in [("All",items),("Exact",[r for r in items if r[2]=="qokeey"])]:
        results = tally(subset)
        print(mode,Counter((r[1],r[3]) for r in subset),results)
        for r in subset:
            yield [mode,*r,*results]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-two-forms.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("mode page word next double line place plain numbered ways hit fixed kept".split())
        wr.writerows(data)
    print(len(data))
    for r in data[:14]:
        print(*r[:9])
