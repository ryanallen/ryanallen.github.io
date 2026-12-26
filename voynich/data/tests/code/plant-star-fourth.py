"""Compare the fourth pages on two sheets to the groups on the other two."""
from collections import Counter
from itertools import product
from statistics import fmean
import importlib
m = importlib.import_module("plant-star-mood")
home = importlib.import_module("plant-star-home")


def contrasts(pages,groups):
    first = [p for s,ps in groups.items() if s.startswith("T") for p in ps]
    assert m.starids-set(first)=={"f111v","f112v"}
    plain = {p:[w for line in home.bath.inside.books.take(pages[p],320) for w in line if w.isalpha()] for p in m.starids}
    counts = Counter(w for p in first for w in plain[p])
    skip = set(sorted(counts,key=lambda w:(-counts[w],w))[:10])
    words = {p:set(a)-skip for p,a in plain.items()}
    def share(p,s):
        a = words[p]
        return fmean(200*len(a&words[q])/(len(a)+len(words[q])) for q in groups[s])
    def row(p,q):
        a,b,c,d = [share(r,s) for r in (p,q) for s in ("T1","T2")]
        return [p,q,*[round(v,5) for v in (a,b,c,d,a-b-c+d)]]
    for p,q in product(groups["T6"],groups["T5"]):
        yield row(p,q)
    yield row("f111v","f112v")


def rows():
    for src,_,pages,groups in m.samples([]):
        for row in contrasts(pages,groups):
            yield [src,*row]


if __name__=="__main__":
    data = list(rows())
    home.save("plant-star-fourth","source left right a b c d difference",data)
    for row in data:
        print(*row)
