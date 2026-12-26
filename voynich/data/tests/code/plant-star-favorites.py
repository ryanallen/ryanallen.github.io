"""Count shared words across leaves with and without the most frequent spellings."""
from collections import Counter
from statistics import mean
from itertools import islice
import importlib
home = importlib.import_module("plant-star-home")


def rates(pages,groups,start,stop,ref):
    stars = [p for s,ps in groups.items() if s.startswith("T") for p in ps]
    words = {p:[w for line in home.bath.inside.books.take(pages[p],320) for w in line] for p in stars}
    counts = Counter(w for ws in words.values() for w in ws if w.isalpha())
    top = sorted(counts,key=lambda w:(-counts[w],w))[:10]
    for cut in (0,10):
        drop = set(top[:cut])
        def kept(p,end):
            return [w for w in words[p][start:end] if w.isalpha() and w not in drop]
        refs = {p:set(kept(p,ref)) for p in stars}
        for mode in ("All","Once"):
            rates = {}
            for p in stars:
                a = kept(p,stop)
                if mode=="Once":
                    a = set(a)
                for q in stars:
                    if p!=q:
                        rates[p,q] = 100*sum(w in refs[q] for w in a)/len(a)
            for s,ps in groups.items():
                if not s.startswith("T"):
                    continue
                pairs = [(p,q) for p in ps for q in ps if p[:-1]!=q[:-1]]
                assert len(pairs)==4
                cross = [rates[p,q] for p,q in pairs]
                base = [mean(rates[p,r] for r in stars if r not in ps) for p,q in pairs]
                diff = [x-y for x,y in zip(cross,base)]
                yield [s,mode,cut,",".join(top[:cut]) or "-",*[round(x,5) for x in (mean(cross),mean(base),mean(diff),min(diff))]]


def save(name,start,stop,ref):
    data = []
    for src,_,pages,groups in islice(home.bath.samples(),3):
        for row in rates(pages,groups,start,stop,ref):
            data.append([src,*row])
    home.save(name,"source sheet mode cut omitted cross other gap least",data)
    for r in data:
        if r[1]=="T1":
            print(*r[:4],*r[5:],max(t[-2] for t in data if t[0]==r[0] and t[1]!="T1" and t[2:4]==r[2:4]))


if __name__=="__main__":
    save("plant-star-favorites",0,320,190)
