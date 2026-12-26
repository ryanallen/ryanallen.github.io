"""Try both endings on the one star page after the two practice pages."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from statistics import mean

import grid

test = importlib.import_module("star-letter-back")
visitor = importlib.import_module("star-visitor")
choice = test.choice
intro = test.code.split("const w=new Test(T,seed);")[0]
code = intro+visitor.code[visitor.code.index("const options="):].replace(
    "711400+(seed-709000)", "744400+(seed-742000)").replace(
    "w.p.adj_boost*=Number(rule);", "if(rule==='Both') Object.setPrototypeOf(w,Test.prototype);")


def rates(pages,sheets):
    lines = [a for p in sheets for _,_,a in pages[p]]
    words = Counter(w for a in lines for w in a)
    sizes = Counter(len(w) for a in lines for w in a)
    follows = [x.endswith("y") for a in lines for x,y in zip(a,a[1:]) if y.startswith("q")]
    return words,sizes,round(100*mean(follows),6)


def rows(js=code,start=742000,n=24):
    sheets,trial = choice.last.borrow.context(js)
    book = trial(("Book",0))
    scores = choice.scores(book,sheets)
    ref,length,_ = rates(book,sheets)
    def run(job):
        pages = trial(job)
        vals = choice.scores(pages,sheets)
        err = [abs(x-y) for x,y in zip(vals,scores,strict=True)]
        words,sizes,after = rates(pages,sheets)
        assert sum(words.values())==sum(ref.values())==6338
        return [*job,*vals,sum(err[11:17]),sum(err[13:17]),after,sum((words-ref).values()),sum((sizes-length).values())]
    yield run(("Book",0))
    with ThreadPoolExecutor(2) as pool:
        yield from pool.map(run,[(r,start+100*j) for j in range(n) for r in ("Usual","Both")])


if __name__=="__main__":
    data = list(rows())
    first = next(iter(grid.read_tsv(grid.ROOT/"meaning/star-first-choice.tsv")))
    assert list(map(str,data[0][:23]))==list(first.values())
    keys = [*first.keys(),"after","spelling","length"]
    with (grid.ROOT/"meaning/star-offer.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow(keys)
        wr.writerows(data)
    print(len(data))
    for i in range(2,len(keys)):
        target = data[0][i]
        pairs = [(a[i],b[i]) for a,b in zip(data[1::2],data[2::2],strict=True) if min(a[i],b[i])>=0]
        print(keys[i],target,len(pairs),*[round(mean(fn(row[j]) for row in pairs),4)
             for fn in (lambda x:x,lambda x:abs(x-target)) for j in (0,1)],
             sum(abs(b-target)<abs(a-target) for a,b in pairs),sum(abs(b-target)>abs(a-target) for a,b in pairs))
