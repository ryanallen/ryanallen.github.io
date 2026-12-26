"""Compare reference shapes on other lines with readings at the same place."""
from collections import Counter,defaultdict
import csv
import importlib

import grid

old = importlib.import_module("star-okee-places")
numbers = ("@152","@221","@222")


def rows():
    prior = list(old.rows())
    skip = {r[1] for r in prior}
    query = {r[5] for r in prior if "@" in r[5]}|set(old.pair)
    names,c = old.prior.sample()
    groups = defaultdict(list)
    for line in sorted(set(names)-skip):
        a,b,d = [c[k].get(line,[]) for k in ("ZL","IT","RF")]
        (x,m),(y,n),(z,o) = map(old.slots,(a,b,d))
        if not (0<len(x)==len(y)==len(z)):
            continue
        def spans(words,index):
            return {(start,size):words[i] for i,(start,_,size) in index.items()}
        first,second,third = spans(a,m),spans(b,n),spans(d,o)
        words = {k:w for k,w in first.items() if second.get(k)==w}
        exclude = {j for source in (first,second) for (s,h),w in source.items() if w in old.pair for j in range(s,s+h)}
        signs = {j:v for j,v in enumerate(x) if v==y[j] and j not in exclude}
        groups[line.split(".")[0]].append((words,signs,third,z))
    assert all(len(a)>=2 for a in groups.values())
    for name,step in (("Same",0),("Next",1)):
        found = defaultdict(Counter)
        for group in groups.values():
            for i,(_,_,third,z) in enumerate(group):
                words,signs,_,_ = group[(i+step)%len(group)]
                for pos,w in third.items():
                    if w in query:
                        found[w][words.get(pos,"-")] += 1
                for j,v in enumerate(z):
                    if v in numbers:
                        found[v][signs.get(j,"-")] += 1
        for w in [*numbers,*sorted(query)]:
            values = found[w]
            total = sum(values.values())
            for key in sorted(values or {"-":0}):
                yield [name,w,key,values[key],total-values["-"],total,len(groups),sum(map(len,groups.values()))]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-okee-shapes.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("line rf other count agreed total pages lines".split())
        wr.writerows(data)
    print(len(data),data[0][-2:])
    for name,w in sorted({tuple(r[:2]) for r in data}):
        g = [r for r in data if r[:2]==[name,w]]
        print(name,w,*g[0][4:6],[(r[2],r[3]) for r in g if r[2] in ("o","a","d","y",*old.pair) or (r[2]!="-" and name=="Same")])
