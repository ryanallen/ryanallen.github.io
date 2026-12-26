"""Compare the cost of a stronger preference for copying the preceding word."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from statistics import mean

import grid

borrow = importlib.import_module("star-borrow")
repeat = importlib.import_module("star-repeat-share")
allwords = importlib.import_module("star-all-doubles")
code = borrow.fake.made.code.replace("{T,seed}","{T,seed,rule}").replace(
    "const w=new Writer(T,seed);",
    "const w=new Writer(T,seed); w.p.adj_boost*=Number(rule); if(!(w.p.adj_boost>0)) throw Error('weight');")


def score(pages,sheets):
    base = allwords.measure(pages,sheets)
    events = repeat.score(repeat.events(pages,sheets,0),"Pairs")
    assert base[:2]==events[1:3]
    near,total = 0,0
    for p in sheets:
        for _,_,a in pages[p]:
            for d in range(2,6):
                near += sum(x==y for x,y in zip(a,a[d:]))
                total += max(0,len(a)-d)
    details = borrow.report(pages,sheets)
    return [*base[:2],events[3],base[3],round(100*near/total,7),details[6],details[2],details[4]]


def rows(start=684000,n=16,steps=(1,1.5,2)):
    sheets,trial = borrow.context(code)
    def run(job):
        return [*job,*score(trial(job),sheets)]
    yield run((0,0))
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(run,[(rule,start+100*j) for j in range(n) for rule in steps])


def save(data,name):
    with (grid.ROOT/("meaning/"+name+".tsv")).open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("weight seed doubles types draw most near variety high average".split())
        wr.writerows(data)
    print(data[0])
    ref = [r for r in data if r[0]==1]
    for rule in sorted({r[0] for r in data[1:]}):
        group = [r for r in data if r[0]==rule]
        assert all(r[1]==s[1] for r,s in zip(group,ref,strict=True))
        print(rule,len(group),sum(r[4]<0 for r in group))
        for f in (lambda r,j:r[j],lambda r,j:abs(r[j]-data[0][j])):
            print([round(mean(f(r,j) for r in group if j!=4 or r[4]>=0),5) for j in range(2,10)])
        print([sum(abs(r[j]-data[0][j])<abs(s[j]-data[0][j]) for r,s in zip(group,ref)) for j in range(2,10)])


if __name__=="__main__":
    data = list(rows())
    old = {int(r["seed"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-all-doubles.tsv") if r["source"]=="Shared"}
    for r in data[1::3]:
        assert r[2:4]+r[5:6]==[int(old[r[1]][key]) for key in ("total","different","wins")]
    save(data,"star-one-back")
