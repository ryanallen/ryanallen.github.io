"""Check the ending prediction test in readable medieval German."""
from collections import Counter
import csv
import importlib
from random import Random
from statistics import mean

import grid

prior = importlib.import_module("star-okee-hold")
stack = importlib.import_module("stack-check")


def sections(words,sizes):
    data = {}
    at = 0
    for s,n in sorted(sizes.items()):
        picked = Counter(words[at:at+n])
        data[s] = {x:(picked[x,True],picked[x,False]) for x in sorted({x for x,_ in picked})}
        at += n
    assert at==len(words)
    return data


def rows():
    rng = Random(760)
    book = prior.prior.old.samples()["Book",0]
    sizes = {s:sum(map(sum,table.values())) for s,table in book.items()}
    need = sum(sizes.values())
    assert need==909
    for path in sorted((grid.ROOT/"sources/corpora/rem").glob("*.xml")):
        label,pages = stack.german(path,True)
        if len(pages)<10:
            continue
        choices = [(w[:-1],True) if w.endswith("en") else (w,False)
                   for page in pages for line in page for w in line
                   if (w.endswith("e") and len(w)>1) or (w.endswith("en") and len(w)>2)]
        if len(choices)<need:
            yield [label,len(choices),"Short","-",0,0,0,0,0,0,0,0]
            continue
        words = choices[:need]
        counts = Counter(x for x,_ in words)
        top = min(counts,key=lambda x:(-counts[x],x))
        data = sections(words,sizes)
        for drop in ("-",top):
            sample = {s:{x:v for x,v in table.items() if x!=drop} for s,table in data.items()}
            _,values = prior.score(sample)
            score = values[3]
            shuffled = [prior.score(prior.prior.old.shuffled(sample,rng))[1][3] for _ in range(49)]
            yield [label,len(choices),"All" if drop=="-" else "Omit",drop,values[0],
                   sum(v[0] for table in sample.values() for v in table.values()),values[1],
                   score,values[4],round(mean(shuffled),9),max(shuffled),sum(x>=score for x in shuffled)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-okee-german.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("file eligible rule drop words longer better gain equal mean high matched".split())
        wr.writerows(data)
    print(len(data),Counter(r[2] for r in data))
    for mode in ("All","Omit"):
        sub = [r for r in data if r[2]==mode]
        print(mode,len(sub),sum(r[7]>0 for r in sub),sum(r[7]>.001325726 for r in sub),
              sum(r[-1]==0 for r in sub),round(mean(r[7] for r in sub),6),round(mean(r[9] for r in sub),6))
        print(min(sub,key=lambda r:r[7]),max(sub,key=lambda r:r[7]))
