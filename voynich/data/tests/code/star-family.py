"""Give one existing family a larger last-word weight on invented star pages."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from statistics import mean

import grid

last = importlib.import_module("star-one-back")
tall = importlib.import_module("star-tall")
code = last.borrow.fake.made.code.replace("{T,seed}","{T,seed,rule}").replace(
    "const w=new Writer(T,seed);",
    """
    const key="gallows+e+dy/y";
    if(rule==="Family") T.family[key]=2*(T.family[key]??1);
    const w=new Writer(T,seed);
    if(rule==="All") w.p.adj_boost*=2;
    """)


def report(pages,sheets):
    scores = last.score(pages,sheets)
    words,seen,hits,expected = tall.stats(pages,sheets)
    lead = sum(hits[w] for w in tall.leaders)
    other = sum(hits[w] for w in hits if tall.family(w) in tall.categories)
    outside = scores[0]-lead-other
    return [*scores,lead,other,outside]


def rows(start=684000,n=16):
    sheets,trial = last.borrow.context(code)
    def run(job):
        return [*job,*report(trial(job),sheets)]
    yield run(("Book",0))
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(run,[(rule,start+100*j) for j in range(n) for rule in ("Usual","All","Family")])


def save(data,name):
    with (grid.ROOT/("meaning/"+name+".tsv")).open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed doubles types draw most near variety high average leaders rest outside".split())
        wr.writerows(data)
    print(data[0])
    for i in range(1,4):
        group = data[i::3]
        print(group[0][0],len(group),min(r[2] for r in group))
        for fn in (lambda x,t:x,lambda x,t:abs(x-t)):
            print([round(mean(fn(r[j],data[0][j]) for r in group if r[j]>=0),4) for j in range(2,13)])
        print([sum(abs(r[j]-data[0][j])<abs(s[j]-data[0][j]) for r,s in zip(group,data[1::3])) for j in range(2,13)])


if __name__=="__main__":
    data = list(rows())
    old = {(int(r["seed"]),r["weight"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-one-back.tsv")}
    for r in data[1:]:
        if r[0]!="Family":
            prev = old[r[1],"1" if r[0]=="Usual" else "2"]
            assert list(map(str,r[2:10]))==list(prev.values())[2:]
    save(data,"star-family")
