"""Check the same boundaries after excluding doubles and line edges."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import itertools

import grid
import numpy as np

direction = importlib.import_module("plant-direction")


def test(readable):
    def cuts(a,b):
        line = a+b
        for i in range(1,len(line)):
            x,y = line[i-1:i+1]
            if x in readable and y in readable and abs(i-len(a))>1:
                yield (x,y,i<len(a),i>1 and i<len(line)-1)
    def details(raw,blocks,where,words):
        signs = grid.eva_signs if raw[0] in ("Book","Fake","Fresh") else list
        names = ["All","Distinct","Inside","Side","Both"]
        by = {k:defaultdict(list) for k in names}
        for number,(s,a,b,c,d) in enumerate(blocks):
            for p,q in itertools.product(cuts(a,b),cuts(c,d)):
                i,j,k,l = (words[z] for z in (p[0],p[1],q[0],q[1]))
                if i==k or j==l or not (signs(i)[-1]==signs(k)[-1] or signs(j)[0]==signs(l)[0]):
                    continue
                distinct = len({i,j,k,l})==4
                inside = p[3] and q[3]
                side = p[2]==q[2]
                hits = [(u,v,n) for u,v,n in [(i,j,1),(k,l,1),(i,l,-1),(k,j,-1)]
                        if where.get((u,v),set())-{s}]
                for name,ok in zip(names,[True,distinct,distinct and inside,distinct and side,
                                          distinct and inside and side],strict=True):
                    if ok:
                        by[name][s,number].append(hits)
        out = []
        for name,items in by.items():
            contribution = defaultdict(float)
            sheets = defaultdict(float)
            for (s,num),choices in items.items():
                sheets[s] += 0
                for hits in choices:
                    for u,v,n in hits:
                        contribution[u,v] += n/len(choices)
                        sheets[s] += n/len(choices)
            total = sum(sheets.values())
            count = len(items)
            assert count and abs(total-sum(contribution.values()))<1e-7
            low = total-max([0,*contribution.values()])
            out.append([*raw[:2],name,count,sum(map(len,items.values())),len(sheets),
                        sum(x>1e-9 for x in sheets.values()),sum(x< -1e-9 for x in sheets.values()),
                        round(50*total/count,6),round(50*low/count,6)])
        return out
    return details


def rows(measure=test):
    t,w,_ = direction.ends.visitor.context()
    details = measure(set(w))
    for group in direction.rows(details):
        yield from group
    _,blocks,edges = direction.layouts(t,w)
    def trial(seed):
        fake = direction.ends.warm.generate(dict(t,on=False),seed,"List",w,direction.code)
        where = defaultdict(set)
        for sheet,x,y in edges:
            where[fake[x],fake[y]].add(sheet)
        return details(["Fresh",seed],blocks,where,fake)
    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(trial,[643000+i*100 for i in range(16)]):
            yield from batch


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-distinct.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed group blocks choices sheets wins losses gain low".split())
        wr.writerows(data)
    assert data[0][4]==537 and data[0][-2]==4.332152
    for row in data[:5]:
        z = [r[-2] for r in data if r[0]=="Fresh" and r[2]==row[2]]
        print(row,round(np.mean(z),5),max(z),sum(x>=row[-2] for x in z))
    for r in dict.fromkeys(row[0] for row in data):
        print(r,np.mean([row[-2] for row in data if row[0]==r and row[2]=="Both"]))
