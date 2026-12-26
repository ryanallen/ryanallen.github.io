"""Locate rare words in long readable chapters and bath pages."""
from collections import Counter,defaultdict
from itertools import combinations
from statistics import mean
import csv
import importlib
import numpy as np
import formula
import grid

trial = importlib.import_module("bath-letter-choices")
four = importlib.import_module("plant-four")


def cases():
    german = list(four.endings.herbals())[1][1]
    latin = [[w for line in e["lines"] for w in line] for e in formula.macer_entries()]
    for label,entries in [("German",list(map(four.strip_head,german))),("Verse",latin)]:
        yield label,0,[ws[-144:] for ws in entries if len(ws)>=144][:16]
    for src,seed,pages,_ in trial.prior.prior.cases("biological",range(831000,832200,100)):
        yield src,seed,[ws[-144:] for ws in pages.values()]
    for src,seed,pages,_ in trial.cases("biological",range(831000,832200,100)):
        if src!="Base":
            yield src,seed,[ws[-144:] for ws in pages.values()]


def stretch(book,letters,orders,part,outside):
    data = [ws[part*36:(part+1)*36] for ws in book]
    bg = [ws[:part*36]+ws[(part+1)*36:] for ws in book] if outside else data
    freq = Counter(w for ws in data for w in ws)
    other = Counter(w for ws in bg for w in ws)
    bins = defaultdict(list)
    vec = {w:[int(c in w) for c in letters] for w in set(freq)|set(other)}
    prof,ids = [],[]
    for k,(ws,refs) in enumerate(zip(data,bg)):
        rep = [vec[w] for w in refs if other[w]>1 and freq[w]!=1]
        if not rep:
            continue
        for w in ws:
            if freq[w]==1:
                bins[len(w)].append((len(prof),w))
        ids.append(k)
        prof.append(np.mean(rep,axis=0))
    pairs = [(i,j,u,v) for group in bins.values() for (i,u),(j,v) in combinations(group,2) if i!=j]
    i,j,u,v = zip(*pairs)
    left,right = np.array(i),np.array(j)
    code = left*16+right
    weights = 1/np.bincount(code)[code]
    diff = np.array([vec[w] for w in u])-np.array([vec[w] for w in v])
    values = diff@np.array(prof).T
    row = np.arange(len(diff))
    def score(order):
        d = values[row,order[left]]-values[row,order[right]]
        return 50+50*np.average(np.sign(d.round(10)),weights=weights)
    order = orders[:,ids].argsort(axis=1)
    return len(set(code)),len(pairs),np.array([score(x) for x in order])


def rows():
    rng = np.random.default_rng(831)
    orders = np.vstack([np.arange(16),rng.random((199,16))])
    for src,seed,book in cases():
        assert len(book)==16 and all(len(ws)==144 for ws in book)
        freq = Counter(c for ws in book for w in ws for c in set(w) if c.isalpha())
        letters = sorted(c for c,v in freq.items() if .05*2304<=v<=.95*2304)
        for label in ("Inside","Outside"):
            data = [stretch(book,letters,orders,i,label=="Outside") for i in range(4)]
            scores = np.mean([s for _,_,s in data],axis=0)
            yield [src,seed,label,len(letters),sum(a for a,_,_ in data),sum(b for _,b,_ in data),
                   round(scores[0],6),round(scores[1:].mean(),6),int((scores[1:]>=scores[0]-1e-9).sum())]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/bath-letter-books.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial test letters pairs words right mixed matches".split())
        wr.writerows(data)
    for r in data:
        if not r[1]:
            print(*r,*(sum(t[0]==k and t[2]==r[2] and t[6]>=r[6] for t in data)
                       for k in ("Usual","End","Letters")))
