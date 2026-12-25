"""Compare neighboring spellings under different orders of the same words.

    python tools/labels-order.py sources/corpora

Use typed letters. Repeated instances remain separate in permutations.
"""
from collections import Counter
import csv
from functools import lru_cache
import grid
import importlib
from itertools import permutations
from math import factorial
import random
from rapidfuzz.distance.Levenshtein import distance

pool=importlib.import_module("labels-pool")


def scores(words):
    n=len(words)
    links=tuple(tuple(int(distance(a,b)<=1) for b in words) for a in words)
    actual=sum(links[i][i+1] for i in range(n-1))
    return actual,links


@lru_cache(None)
def orders(links):
    n=len(links)
    hist=Counter()
    for order in permutations(range(n)):
        hist[sum(links[x][y] for x,y in zip(order,order[1:]))]+=1
    assert sum(hist.values())==factorial(n)
    return hist


def row(group,loc,ws):
    actual,links=scores(ws)
    hist=orders(links)
    n=sum(hist.values())
    return [group,loc," ".join(ws),len(ws),sum(a==b for a,b in zip(ws,ws[1:])),actual,
            round(sum(k*v for k,v in hist.items())/n,5),sum(v for k,v in hist.items() if k>=actual),n]


def books():
    for r in grid.read_voynich():
        if r["unit"]=="P" and not r["sequence"] and r["section"]=="B" and r["hand"]=="2":
            ws=grid.words_of(r["body"],False)
            for j in range(len(ws)-4):
                part=ws[j:j+5]
                if all(w.isalpha() and 4<=len(w)<=6 for w in part):
                    yield "Bath writing",r["locus"]+" word "+str(j+1),part
    rng=random.Random(330)
    for group in ("Independent","Repeated","Changed"):
        for trial in range(1000):
            words=[]
            for i in range(5):
                w="".join(rng.choices("abcdef",k=5))
                if i and group!="Independent":
                    w=words[-1]
                    if group=="Changed":
                        j=rng.randrange(5)
                        w=w[:j]+rng.choice("abcdef".replace(w[j],""))+w[j+1:]
                words.append(w)
            yield group,trial,words


def main():
    lines=pool.examine()
    rows=[]
    for first in sorted(lines):
        if all(len(lines.get(i,[]))==1 for i in range(first,first+5)):
            ws=[lines[i][0] for i in range(first,first+5)]
            rows.append(row("Five labels",first,ws))
    for order in permutations([50,51,52]):
        ws=sum([lines[i] for i in (*order,53,54,55,56)],[])
        rows.append(row("Whole block"," ".join(map(str,order)),ws))
    for order in permutations([54,55,56]):
        rows.append(row("Three lines"," ".join(map(str,order)),[lines[i][0] for i in order]))
    print(*rows,sep="\n")
    summary={}
    for group,loc,ws in books():
        data=row(group,loc,ws)
        c=summary.setdefault(group,Counter())
        c.update({"sets":1,"pairs":data[5],"average":data[6],"two":int(data[5]>=2),"same":data[4]})
        if group=="Bath writing":
            rows.append(data)
    for group,c in summary.items():
        print(group,c)
        if group!="Bath writing":
            rows.append([group,c["sets"],"Totals",5,c["same"],c["pairs"],round(c["average"],5),"-","-"])
    with (grid.ROOT/"meaning/labels-order.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group start words size same near average high orders".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
