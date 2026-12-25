"""Compare five common label matches with whole pages and equal word samples.

    python tools/labels-five.py sources/corpora

A sample is drawn without replacement from the paragraph words in the
first copy. Keep the five target spellings fixed throughout.
"""
from collections import Counter
import csv
import grid
import importlib
from math import comb,prod

deal=importlib.import_module("labels-deal")
near=deal.near


def all_five(values,words,n):
    counts=Counter(values)
    total=comb(len(values),n)
    if any(counts[w]==0 for w in words):
        return 0
    favorable=0
    for mask in range(1<<len(words)):
        gone=sum(counts[w] for i,w in enumerate(words) if (1<<i)&mask)
        favorable+=(-1)**mask.bit_count()*comb(len(values)-gone,n)
    assert 0<=favorable<=total
    return round(favorable/total,8)


def main():
    assert all_five("abcabc","abc",3)==.4
    groups=list(deal.rank.sets())[:-1]
    names,paras=deal.reliable(set().union(*(set(body) for _,body,_ in groups)))
    miss,total=[],[]
    for name,body,labels in groups:
        matrix=deal.deal(body,labels,"5 to 19",(names,paras))
        hist=near.exact([[int(v>=5) for v in r] for r in matrix])
        miss.append(hist[0])
        total.append(sum(hist.values()))
        print(name,sum(hist.values())-hist[0],sum(hist.values()))
    print("Any page",prod(total)-prod(miss),prod(total),1-prod(miss)/prod(total))
    name,body,labels=next(group for group in groups if "Baths" in group[0])
    source="f75v"
    freq=Counter(w for p in body if p!=source for w in set(body[p]))
    common=sorted(w for w in labels[source]&names[source] if freq[w]>=5)
    print(common)
    assert len(common)==5
    equal=min(map(len,body.values()))
    pool=sum(body.values(),[])
    rows=[]
    for p,ws in sorted(body.items()):
        hits=set(common)&set(ws)
        usable=len(names[p]&labels[p]) if p in labels else "-"
        rows.append([p,len(ws),len(labels.get(p,[])),usable,len(hits),len(hits&paras[p]),
                     " ".join(sorted(set(common)-hits)) or "-",equal,all_five(ws,common,equal),
                     all_five(pool,common,len(ws)),all_five(pool,common,equal)])
    print(*rows,sep="\n")
    print("Expected equal",sum(r[8] for r in rows),sum(r[9] for r in rows),sum(r[10] for r in rows))
    with (grid.ROOT/"meaning/labels-five.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page length labels agreed hits three missing sample equal mix short".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
