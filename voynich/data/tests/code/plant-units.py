"""Try other counts of signs at the space between four different words."""
from collections import defaultdict
import csv
import importlib
import itertools

import grid
import numpy as np

distinct = importlib.import_module("plant-distinct")
signs = importlib.import_module("plant-join").signs


def test(readable):
    def cuts(a,b):
        return [(x,y) for part in (a[:-1],b[1:]) for x,y in zip(part,part[1:])
                if x in readable and y in readable]
    def compare(raw,blocks,where,words):
        book = raw[0] in ("Book","Fake","Fresh")
        read = [("Letters",grid.eva_signs),("Joined",signs)] if book else [("Letters",list)]
        start = [(name,n) for name,_ in read for n in (1,2)]
        by = {key:defaultdict(list) for key in start}
        def same(a,b,n,end):
            if min(len(a),len(b))<n:
                return False
            return (a[-n:]==b[-n:]) if end else (a[:n]==b[:n])
        for row,(s,a,b,c,d) in enumerate(blocks):
            def hit(i,j):
                return int(bool(where.get((i,j),set())-{s}))
            for (x,y),(z,v) in itertools.product(cuts(a,b),cuts(c,d)):
                i,j,k,l = (words[q] for q in (x,y,z,v))
                if len({i,j,k,l})!=4:
                    continue
                gain = hit(i,j)+hit(k,l)-hit(i,l)-hit(k,j)
                for name,method in read:
                    g,h,f,e = map(method,(i,j,k,l))
                    for n in (1,2):
                        if same(g,f,n,True) or same(h,e,n,False):
                            by[name,n][s,row].append(gain)
        out = []
        for key,groups in by.items():
            votes = defaultdict(float)
            for (s,_),scores in groups.items():
                votes[s] += np.mean(scores)
            count = len(groups)
            assert count>0
            out.append([*raw[:2],*key,count,len(votes),sum(map(len,groups.values())),
                        sum(np.count_nonzero(v) for v in groups.values()),
                        sum(v>1e-9 for v in votes.values()),sum(v< -1e-9 for v in votes.values()),
                        round(50*sum(votes.values())/count,6)])
        return out
    return compare


if __name__=="__main__":
    data = list(distinct.rows(test))
    with (grid.ROOT/"meaning/plant-units.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed rule size blocks sheets choices unequal wins losses gain".split())
        wr.writerows(data)
    for row in data[:4]:
        x = [r[-1] for r in data if r[2:4]==row[2:4] and r[0]=="Fresh"]
        print(row,round(np.mean(x),5),max(x),sum(v>=row[-1] for v in x))
    for name in dict.fromkeys(r[0] for r in data):
        x = [r[-1] for r in data if r[0]==name and r[2]=="Letters" and r[3]==2]
        print(name,round(np.mean(x),4),sum(v>0 for v in x))
