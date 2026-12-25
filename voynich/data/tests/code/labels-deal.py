"""Count matches by outside frequency as whole piles change places.

    python tools/labels-deal.py sources/corpora
"""
from collections import Counter
import csv
import grid
import importlib
import random

rank=importlib.import_module("labels-rank")
near=rank.near
readers=importlib.import_module("labels-readers")


def reliable(pages):
    base,_=readers.index(grid.read_voynich())
    labs1,text1=readers.index(readers.read("IT2a-n.txt",pages))
    labs2,text2=readers.index(readers.read("RF1b-e.txt",pages))
    names={p:{w for l,w in base[p].items() if w==labs1[p].get(l)==labs2[p].get(l)} for p in pages}
    return names,{p:text1[p]&text2[p] for p in pages}


def deal(body,labels,band,strict):
    pages=sorted(labels)
    freq=Counter(w for words in body.values() for w in set(words))
    choices={p:set(labels[p]) for p in pages}
    text={p:set(body[p]) for p in pages}
    if strict:
        names,paras=strict
        for p in pages:
            choices[p]&=names[p]
            text[p]&=paras[p]
    # Only a hit on the destination page contributes. That page contributes
    # exactly one to the number of pages with this spelling.
    matches={p:{w for w in text[p] if band=="All" or rank.band(freq[w]-1)==band} for p in pages}
    return [[len(choices[p]&matches[q]) for q in pages] for p in pages]


def trials(table):
    rng=random.Random(326)
    order=list(range(len(table)))
    values=Counter()
    for i in range(10000):
        rng.shuffle(order)
        values[sum(r[k] for k,r in zip(order,table))]+=1
    return values


def main():
    groups=list(rank.sets())
    checked=reliable(set().union(*(labels.keys() for _,_,labels in groups[:-1])))
    rows=[]
    for key,parts,strict in (("Voynich",groups[:-1],None),("All three copies",groups[:-1],checked),
                             ("Latin",groups[-1:],None)):
        for band in ("All",*rank.bands[:3]):
            hist=Counter({0:1})
            own=0
            for name,body,labels in parts:
                table=deal(body,labels,band,strict)
                own+=sum(r[i] for i,r in enumerate(table))
                hist=near.combine(hist,trials(table) if key=="Latin" else near.exact(table))
            total=sum(hist.values())
            high=sum(v for j,v in hist.items() if j>=own)
            expected=sum(j*v for j,v in hist.items())/total
            rows.append([key,band,own,round(expected,5),high,total,round(100*high/total,4)])
            print(*rows[-1])
    assert [r[2] for r in rows[:4]]==[17,2,3,12] and rows[4][2]==12 and rows[8][2]==4
    with (grid.ROOT/"meaning/labels-deal.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book band own expected high total percent".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
