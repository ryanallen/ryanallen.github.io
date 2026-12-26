"""Compare early and late sheets with the same amount of writing on each."""
from collections import Counter,defaultdict
import csv
import importlib
import re
import numpy as np
import grid

prior = importlib.import_module("plant-favorites-order")


def share(pages):
    c = Counter(w for page in pages for w in page)
    return 100*sum(sorted(c.values(),reverse=True)[1:12])/sum(c.values())


def pair(ps):
    for p in ps:
        if re.fullmatch(r"f\d+r\d*",p) and p.replace("r","v") in ps:
            return [p,p.replace("r","v")]
    raise ValueError(ps)


def rows():
    for src,seed,pages,names in prior.inputs():
        sheets = defaultdict(list)
        for p,words in pages.items():
            assert len(words)>=36
            sheets[names[p]].append(p)
        assert len(sheets)==20
        for part,cut in (("Start",slice(36)),("End",slice(-36,None))):
            values = {}
            for sheet,ps in sheets.items():
                small = {p:pages[p][cut] for p in ps}
                front,back = pair(ps)
                v = [share([small[front],small[back]]),share([small[front]]),share([small[back]]),
                     np.mean([share([ws]) for ws in small.values()]),share(small.values())]
                values[sheet] = v
                if not seed:
                    yield [src,seed,part,"Sheet",sheet,str(len(ps)),str(sum(len(pages[p]) for p in ps)),
                           " ".join(ps),*[str(round(x,5)) for x in v],"-","-","-","-"]
            for rule,index in [("Pair",0),("Front",1),("Back",2),("Page",3),("Four",4),("Omit C1",0),("Omit O1",0)]:
                v = np.array([s[index] for k,s in values.items()
                              if (rule!="Four" or len(sheets[k])==4) and rule!="Omit "+k])
                orders = np.random.default_rng(788).random((1999,len(v))).argsort(axis=1)
                start,end = v[:5].mean(),v[-5:].mean()
                mixed = v[orders]
                dif = mixed[:,-5:].mean(axis=1)-mixed[:,:5].mean(axis=1)
                tail = int((np.abs(dif)>=abs(end-start)-1e-10).sum())
                yield [src,seed,part,rule,*(["-"]*9),*[str(round(x,5)) for x in (start,end,end-start)],str(tail)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-sheet-size.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial part rule sheet count words pages pair front back page all early late gap tail".split())
        wr.writerows(data)
    for part in ("Start","End"):
        for rule in ("Pair","Front","Back","Page","Four","Omit C1","Omit O1"):
            sub = [r for r in data if (r[2],r[3])==(part,rule)]
            print(part,rule,[(round(float(r[-2]),2),r[-1]) for r in sub[:3]],
                  *[round(np.mean([float(r[-2]) for r in sub if r[0]==src]),2) for src in ("Usual","Both")])
