"""Compare the frequency of a written ending on equal samples.

    python tools/plant-ending.py sources/corpora
"""
import collections
import csv
import grid
import numpy as np

N=5000
sizes=(35,50,80)


def score(counts,n,a,b):
    pos=(counts/n-a)/(b-a)
    return ((pos>=1/3)&(pos<=2/3)).mean(axis=1),((pos-.5)**2).mean(axis=1)


def row(name,n,m,a,b,values):
    middle,square=score(values,n,a,b)
    return [name,n,m,a,b,values.mean()/n,
            *np.quantile(middle,[.025,.5,.975]),*np.quantile(square,[.025,.5,.975])]


def controls(rng,n,m,a,b,tag):
    for name,probs in [("Two",np.repeat([a,b],m)),("Slope",np.linspace(a,b,2*m))]:
        values=rng.binomial(n,probs,(N,2*m))
        yield row(tag+name,n,2*m,a,b,values)


def practice():
    rng=np.random.default_rng(175)
    return [r for n in sizes for r in controls(rng,n,20,.04,.24,"Practice ")]

def groups(n):
    pages=collections.defaultdict(list)
    for r in grid.read_voynich():
        if r["unit"]=="P" and not r["sequence"]:
            key=r["section"],r["hand"],r["currier"] or "?",r["page"]
            pages[key].extend(w.endswith("dy") for w in grid.words_of(r["body"],False) if w.isalpha())
    out=collections.defaultdict(list)
    for (section,hand,currier,p),flags in sorted(pages.items()):
        if len(flags)>=n:
            out[section,hand,currier].append((sum(flags),len(flags)))
    return out


def sample(rng,pages,n):
    hits,total=np.array(pages).T
    return rng.hypergeometric(hits,total-hits,n,size=(N,len(hits)))


def study():
    rng=np.random.default_rng(1751)
    for n in sizes:
        data=groups(n)
        first,second=("H","1","A"),("H","2","B")
        m=min(len(data[first]),len(data[second]))
        a,b=[np.mean([hits/total for hits,total in data[key]]) for key in (first,second)]
        assert 0<a<b<1
        yield from controls(rng,n,m,a,b,"Model ")
        sides=[]
        for key in (first,second):
            counts=sample(rng,data[key],n)
            sides.append(rng.permuted(counts,axis=1)[:,:m])
        yield row("Plants",n,2*m,a,b,np.column_stack(sides))
        for key,pages in sorted(data.items()):
            yield row(" ".join(key),n,len(pages),a,b,sample(rng,pages,n))


def main():
    rows=practice()+list(study())
    with (grid.ROOT/"meaning/plant-ending.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group words pages a b rate low middle high near square far".split())
        for rowdata in rows:
            values=[round(float(v),6) if isinstance(v,float) else v for v in rowdata]
            if values[1]==50 or values[0] in ("Plants","Model Two","Model Slope"):
                print(*values)
            w.writerow(values)
    print(len(rows))


if __name__=="__main__":
    main()
