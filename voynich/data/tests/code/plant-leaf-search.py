"""Give shuffled drawings and invented words the same choice of leaf clues."""
from collections import Counter
import csv
import importlib
import numpy as np
import grid

size = importlib.import_module("plant-chol-size")
edge = size.edge
traits = ["Smooth","Large","Very large"]


def features(pages,plants,labels):
    marks = [set(p for p in labels if labels[p])]+[set(size.marks(pages,plants,b)) for b in (False,True)]
    return np.array([[int(p in group) for group in marks] for p in pages],float)


def choices(pages):
    freq = Counter(w for ws in pages.values() for w in ws)
    seen = Counter(w for ws in pages.values() for w in set(ws))
    return sorted((w for w in seen if freq[w]>=20 and seen[w]>=8),key=lambda w:(-seen[w],w))


def shuffles(n,groups):
    rng = np.random.default_rng(776)
    ix = np.tile(np.arange(n),(5000,1))
    for g in groups:
        ix[1:,g] = np.asarray(g)[rng.random((4999,len(g))).argsort(axis=1)]
    return ix


def search(pages,words,x,groups,order=None):
    y = np.array([[w in ws for w in words] for ws in pages.values()],float)
    expected = np.zeros((x.shape[1],len(words)))
    variance = np.zeros_like(expected)
    for g in groups:
        n = len(g)
        if n<2:
            expected += x[g].T @ y[g]
            continue
        a,b = x[g].sum(axis=0)[:,None],y[g].sum(axis=0)[None,:]
        expected += a*b/n
        variance += a*b*(n-a)*(n-b)/(n*n*(n-1))
    # Permute whole pictures, keeping all three labels together.
    z = x[None,:,:] if order is None else x[order]
    hits = z.transpose(0,2,1) @ y
    scores = (hits-expected)/np.sqrt(np.where(variance>0,variance,1))
    scores[:,variance==0] = -np.inf
    return np.round(scores,9),hits[0],expected,y.sum(axis=0)


def rows():
    t,w,names,plants = edge.layout()
    sheets,labels = edge.groups(names,plants)
    real = edge.words(w,labels)
    x = features(real,plants,labels)
    assert list(x.sum(axis=0))==[41,8,5]
    groups = [[list(real).index(p) for p in ps] for ps in sheets.values()]
    order = shuffles(len(real),groups)
    results = []
    for seed in [0,*range(776000,779200,100)]:
        pages = real if not seed else edge.words(edge.warm.generate(t,seed,"Usual",w,edge.made.code),labels)
        assert list(map(len,pages.values()))==list(map(len,real.values()))
        words = choices(pages)
        results.append((seed,words,*search(pages,words,x,groups,None if seed else order)))
    common = min(len(r[1]) for r in results)
    assert common>0
    for kind in ("All","Equal"):
        for seed,words,scores,hits,expected,seen in results:
            n = common if kind=="Equal" else len(words)
            a = scores[:,:,:n]
            best = a.max(axis=(1,2))
            i,j = np.unravel_index(a[0].argmax(),a[0].shape)
            assert np.isfinite(best[0])
            r = [kind,"Fake" if seed else "Book",str(seed),n,traits[i],words[j],int(seen[j]),
                 int(hits[i,j]),round(expected[i,j],4),best[0],"-","-"]
            if not seed:
                r[-2:] = [str(int((a[1:,i,j]>=best[0]).sum())),str(int((best[1:]>=best[0]).sum()))]
                if kind=="All":
                    win = i,words[j]
            yield r
    i,word = win
    for src,pages,*_ in size.sample():
        assert list(pages)==list(real)
        for skip in [None,*sheets] if src=="ZL" else [None]:
            keep = [p for p in pages if names[p]!=skip]
            small = {p:pages[p] for p in keep}
            blocks = [[keep.index(p) for p in ps] for k,ps in sheets.items() if k!=skip]
            a,h,e,y = search(small,[word],x[[list(real).index(p) for p in keep]],blocks)
            yield ["Check",src,skip or "None",1,traits[i],word,int(y[0]),int(h[i,0]),round(e[i,0],4),
                   a[0,i,0] if np.isfinite(a[0,i,0]) else "NA","-","-"]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-leaf-search.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule source trial words feature word pages hits expected score single any".split())
        wr.writerows(data)
    for kind in ("All","Equal"):
        book,*fakes = [r for r in data if r[0]==kind]
        print(*book,"Fakes",sum(r[9]>=book[9] for r in fakes),len(fakes))
    tests = [r for r in data if r[0]=="Check"]
    for r in tests:
        if r[2]=="None":
            print(*r)
    rest = [r[9] for r in tests if r[2]!="None"]
    print(len(rest),min(rest),max(rest))
