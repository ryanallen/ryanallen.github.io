"""Check which lines can change the exact whole-run count."""
from collections import Counter
import csv
import importlib
from itertools import groupby

import grid

exact = importlib.import_module("star-winners")
fake = exact.test.fake


def variable(pages,sheets):
    for p in sorted(sheets):
        for l,i,a in pages[p]:
            parts = [list(g) for keep,g in groupby(a,key=lambda w:w in (exact.a,exact.b)) if keep]
            if not any(len(r)>1 for r in parts):
                continue
            prob = Counter()
            for (_,_,z),ways in exact.outcomes(parts).items():
                prob[z] += ways
            pattern = " ".join("".join("A" if w==exact.a else "B" for w in r) for r in parts)
            yield (p,l+"/"+str(i),pattern,exact.score(parts)[2],prob)


def measure(items):
    tally = Counter({0:1})
    total = variable = 0
    for p,l,pattern,k,counts in items:
        total += k
        variable += len(counts)>1
        new = Counter()
        for i,v in tally.items():
            for j,w in counts.items():
                new[i+j] += v*w
        tally = new
    n = sum(tally.values())
    avg = sum(i*v for i,v in tally.items())/n
    tail = sum(v for i,v in tally.items() if i>=total)/n
    return [variable,total,round(avg,7),round(100*tail,7)]


def rows():
    sheets,_,trial = fake.context()
    earlier = {(r["source"],r["spaces"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-winners.tsv") if r["rule"]=="All"}
    for name,space,pages,_,_ in fake.sites.sources():
        items = list(variable(pages,sheets))
        ref = earlier[name,space]
        values = measure(items)
        assert values[0]==int(ref["count"]) and values[-1]==float(ref["runs"])
        yield [name,space,0,"All","-","-",*values]
        for r in items:
            if len(r[-1])>1:
                yield [name,space,0,"Only",r[1],r[2],*measure([r])]
        for x in sorted(set(sheets.values()))+sorted(sheets):
            yield [name,space,0,"Omit",x,"-",*measure([r for r in items if x not in (r[0],sheets[r[0]])])]
    for i in range(32):
        seed = 684000+100*i
        yield ["Shared","Closed",seed,"All","-","-",*measure(variable(trial(("Shared",seed)),sheets))]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-omit.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces seed mode which pattern variable runs mean chance".split())
        wr.writerows(data)
    print(len(data))
    for r in data:
        if r[0]!="Shared" and ((r[0]=="ZL" and r[1]=="Closed") or r[4]=="T6"):
            print(*r)
    fakes = data[-32:]
    print(Counter(r[6] for r in fakes),sum(r[-1]<=data[0][-1] for r in fakes),
          sum(r[-1]<=data[0][-1] and r[6]>=data[0][6] for r in fakes))
