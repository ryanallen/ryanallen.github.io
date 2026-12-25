"""Do pages share words by section or by distance in the present binding?

    python tools/pages-apart.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
from functools import lru_cache
from math import comb
from pathlib import Path
import random
import re
from statistics import mean
import sys
import unicodedata
import grid

SIZE = 50


def sample():
    words = defaultdict(list)
    for r in grid.read_voynich():
        if r["unit"]=="P" and not r["sequence"]:
            words[r["page"]].extend(w for w in grid.words_of(r["body"],False) if w.isalpha())
    seq = {r["page"]:int(r["seq"]) for r in grid.read_tsv(grid.ORDERS) if r["order"]=="present"}
    meta = {r["page"]:(r["hand"],r["currier"],r["section"],r["sheet"][0],seq[r["page"]])
            for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development" and r["hand"].isdigit()
            and len(words[r["page"]])>=SIZE}
    return meta,{k:words[k] for k in meta}


def layout(meta,method):
    result = {}
    for p,(hand,style,part,quire,pos) in meta.items():
        pool = [(abs(qpos-pos),qpart,q) for q,(h,s,qpart,g,qpos) in meta.items()
                if q!=p and (hand,style)==(h,s) and (method!="Gathering" or quire==g)]
        near = [(d,q) for d,t,q in pool if part!=t and d<=5]
        if not near:
            continue
        if method=="Equal distance":
            available = {d for d,t,q in pool if t==part} & {d for d,q in near}
            if available:
                gap = min(available)
                result[p] = ([q for d,t,q in pool if d==gap and t==part],
                             [q for d,q in near if d==gap])
        else:
            same = [q for d,t,q in pool if t==part and d>=10]
            if same:
                result[p] = (same,[q for d,q in near])
    return result


@lru_cache(None)
def prob(n,k):
    return 1-comb(n-k,SIZE)/comb(n,SIZE)


def score(words,pairs):
    # Exact expected number of distinct shared words in two 50-word samples.
    profiles = {p:{w:prob(len(seq),c) for w,c in Counter(seq).items()} for p,seq in words.items()}
    def common(a,b):
        return sum(wt*profiles[b].get(w,0) for w,wt in profiles[a].items())
    return [(mean(common(p,q) for q in a),mean(common(p,q) for q in b)) for p,(a,b) in pairs.items()]


def bible(language,meta):
    f = next((Path(sys.argv[1])/"bible"/"x").rglob(language+".xml"))
    texts = defaultdict(list)
    for book,line in re.findall(r"<seg id=.b\.(\w+)\.[^>]*>([^<]*)<",f.read_text(encoding="utf8")):
        if book in ("GEN","PSA","LEV","MAT","PRO","MAR","EXO"):
            texts[book].extend(re.findall(r"[^\W\d_]+",unicodedata.normalize("NFC",line).lower()))
    mapping = dict(zip("HPBTASC",("GEN","PSA","LEV","MAT","PRO","MAR","EXO")))
    out = {}
    for p in sorted(meta,key=lambda p:meta[p][-1]):
        pool = texts[mapping[meta[p][2]]]
        out[p],texts[mapping[meta[p][2]]] = pool[:SIZE],pool[SIZE:]
        assert len(out[p])==SIZE
    return out


def fake(rng,meta,words,copy):
    pool = defaultdict(list)
    for k,(h,s,t,g,i) in meta.items():
        pool[h,s].extend(words[k])
    recent = {}
    out = {}
    for p,(h,s,t,g,i) in sorted(meta.items(),key=lambda x:x[1][-1]):
        last = recent.get((h,s),[])
        out[p] = [rng.choice(last if last and rng.random()<copy else pool[h,s]) for j in range(SIZE)]
        recent[h,s] = out[p]
    return out


def main():
    rng = random.Random(169)
    meta,words = sample()
    rows = []
    for method in ("Far and near","Gathering","Equal distance"):
        pair = layout(meta,method)
        print(method,len(pair),Counter((meta[p][0],meta[p][2]) for p in pair),sorted(pair))
        if not pair:
            continue
        def add(name,books,pairs=pair):
            results = []
            for book in books:
                vals = score(book,pairs)
                results.append(tuple(map(mean,zip(*vals))))
            a,b = map(mean,zip(*results))
            rows.append([method,name,len(pairs),len(results),f"{a:.4f}",f"{b:.4f}",f"{a-b:.4f}",
                         sum(x>y for x,y in results)])
        add("Manuscript",[words])
        for h in sorted({meta[p][0] for p in pair}):
            add("Hand "+h,[words],{p:v for p,v in pair.items() if meta[p][0]==h})
        for lang in ("English","Latin","German","Spanish"):
            add(lang,[bible(lang,meta)])
        for c in (0,.2):
            add(f"Random with {round(100*c)}% copying",(fake(rng,meta,words,c) for _ in range(200)))
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/pages-apart.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("test book pages books same other difference higher".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
