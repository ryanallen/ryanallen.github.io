"""Compare unlike spellings of the penultimate sign with within-page trades."""
from collections import defaultdict
import csv
import importlib
import random
from statistics import mean

import grid

sites = importlib.import_module("star-double-sites")


def sources():
    t,w,_ = sites.other.around.warm.long.layout()
    gaps = sites.other.around.check.marks(t,w)
    for label,kind in [("Baths","biological"),("Stars","stars")]:
        names = [l for p,ls in zip(t["pages"],t["lines"],strict=True) if p[4]==kind
                 for _,_,_,_,l in ls if (p[0],l) not in gaps]
        for name,space,d in sites.readings.copies(set(names)):
            if name=="RF":
                yield label,space,{l:d[l] for l in names}


def counts(lines,word):
    alt = word[:-2]+"@152y"
    forms = defaultdict(list)
    pairs = []
    for l,words in sorted(lines.items()):
        p = l.split(".")[0]
        for i,w in enumerate(words):
            if w not in (word,alt):
                continue
            if i and words[i-1] in (word,alt):
                pairs.append((p,len(forms[p])-1,l+"/"+str(i)))
            forms[p].append(int(w==alt))
    n = sum(map(len,forms.values()))
    short = sum(map(sum,forms.values()))
    def count(layout):
        return sum(layout[p][i]!=layout[p][i+1] for p,i,_ in pairs)
    observed = count(forms)
    where = " ".join(pos for p,i,pos in pairs if forms[p][i]!=forms[p][i+1])
    if not pairs:
        return [word,n-short,short,0,0,0,-1,-1,"-"]
    pages = sorted({p for p,i,pos in pairs})
    rng = random.Random(718000)
    scores = [count({p:rng.sample(forms[p],len(forms[p])) for p in pages}) for _ in range(4999)]
    return [word,n-short,short,len(pairs),observed,round(mean(scores),6),sum(k>=observed for k in scores),
            sum(k<=observed for k in scores),where or "-"]


if __name__=="__main__":
    data = [[section,space,*counts(lines,word)] for section,space,lines in sources()
            for word in ("qokeedy","chedy","shedy","qokedy","okedy")]
    with (grid.ROOT/"meaning/star-d-forms.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("section spaces word plain short together different mean high low where".split())
        wr.writerows(data)
    for r in data:
        print(*r)
