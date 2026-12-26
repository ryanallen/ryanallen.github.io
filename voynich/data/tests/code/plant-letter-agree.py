"""Place only those words that all three readings put on the same line."""
import importlib
from collections import Counter,defaultdict
from random import Random
import csv
import grid

apart = importlib.import_module("plant-letter-apart")
edge = apart.edge


def masks():
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    sizes = Counter(names[p] for p in labels)
    lines = {l:p[0] for p,ls in zip(t["pages"],t["lines"]) if p[0] in labels and sizes[names[p[0]]]==4
             for _,_,_,_,l in ls}
    copies = {}
    for src,space,text in edge.made.sites.readings.copies(set(lines)):
        if space!="Closed":
            continue
        group = defaultdict(list)
        for l,p in lines.items():
            group[p].extend((l,w) for w in text.get(l,[]) if w.isalpha())
        copies[src] = {p:ws[-36:] for p,ws in group.items()}
    assert set(copies)=={"ZL","IT","RF"}
    mask = {}
    for p,places in copies["ZL"].items():
        use = Counter(places)&Counter(copies["IT"][p])&Counter(copies["RF"][p])
        mask[p] = []
        for i,x in enumerate(places):
            if use[x]:
                mask[p].append(i)
                use[x] -= 1
        assert not +use
    assert len(mask)==64
    return mask,{p:[w for l,w in places] for p,places in copies["ZL"].items()}


def rows():
    mask,first = masks()
    def row(src,seed,pages,names,ix):
        sub = {p:[pages[p][i] for i in ids] for p,ids in ix.items()}
        c = Counter(w for ws in sub.values() for w in ws)
        result = apart.score(dict(apart.sheets(sub,names,0)))
        return [src,seed,sum(c.values()),min(map(len,sub.values())),sum(n==1 for n in c.values()),*result]
    for src,seed,pages,names in apart.cases(range(819000,820200,100)):
        if not seed and src!="ZL":
            continue
        subset = apart.select(pages,names)
        if src=="ZL":
            assert first==subset
        yield row(src,seed,subset,names,mask)
        if src=="ZL":
            rng = Random(824)
            for r in range(199):
                draw = {p:rng.sample(range(36),len(ids)) for p,ids in mask.items()}
                yield row("Random",r+1,subset,names,draw)


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-letter-agree.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial kept minimum singles sheets right mixed low high wins ways matches".split())
        wr.writerows(data)
    print(*data[0])
    for src in ("Random","Usual","Page"):
        sub = [r for r in data if r[0]==src]
        print(src,len(sub),min(r[5] for r in sub),sum(r[6] for r in sub)/len(sub),
              sum(r[6]>=data[0][6] for r in sub))
