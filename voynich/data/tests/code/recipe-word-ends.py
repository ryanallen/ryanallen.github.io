"""Exchange the two ends of whole pages and whole sheets of star text."""
from collections import defaultdict, Counter
import csv
from itertools import product, combinations
import numpy as np
import grid
import texts_all


def samples():
    ids = {r["page"]:r["sheet"] for r in texts_all.R if r["sheet"].startswith("T")}
    assert len(ids)==15 and len(set(ids.values()))==4
    for src in ("ZL","IT","RF"):
        pages = defaultdict(list)
        for r in texts_all.copy(src):
            if r["page"] in ids:
                pages[r["page"]].extend(r["w"])
        assert set(pages)==set(ids) and min(map(len,pages.values()))>=320
        yield src,ids,pages


def evaluate(ids,pages):
    blocks = []
    spots = {}
    for k,p in enumerate(ids):
        for end,ws in enumerate((pages[p][:160],pages[p][-160:])):
            for a in range(0,160,40):
                block = ws[a:a+40]
                for j,w in enumerate(block[:-1]):
                    spots.setdefault(w,{}).setdefault((k,end),(len(blocks),block[j+1]))
                blocks.append(block)
    vocab = {w:i for i,w in enumerate(sorted({w for block in blocks for w in block}))}
    freq = np.array([np.bincount([vocab[w] for w in block],minlength=len(vocab)) for block in blocks])
    dots = freq@freq.T
    words = [(w,ps) for w,ps in spots.items() if len(set(i for i,e in ps))>=8]
    names = list(ids)

    def score(flags,keep=False):
        pairs = hits = base = 0
        details = []
        for w,ps in words:
            items = [(k,*ps[k,f]) for k,f in enumerate(flags) if (k,f) in ps][:8]
            if len(items)!=8:
                continue
            v = vocab[w]
            for (k,i,x),(h,j,y) in combinations(items,2):
                base += int(dots[i,j]-freq[i,v]-freq[j,v]+1)
                pairs += 1
                if x==y:
                    hits += 1
                    if keep:
                        details.append((w,x,names[k],names[h]))
        return pairs,hits,base/1521,100*(hits*1521-base)/(pairs*1521),details
    return score


def flips(ids):
    sheet = list(dict.fromkeys(ids.values()))
    for flags in product(range(2),repeat=len(sheet)):
        yield "Sheets",tuple(flags[sheet.index(s)] for s in ids.values())
    for flags in np.random.default_rng(843).integers(2,size=(999,len(ids))).tolist():
        yield "Pages",tuple(flags)


def rows():
    for src,ids,pages in samples():
        score = evaluate(ids,pages)
        a,b = (score((x,)*15,True) for x in (0,1))
        diff = b[3]-a[3]
        tests = defaultdict(list)
        for mode,flags in flips(ids):
            d = score(tuple(1-f for f in flags))[3]-score(flags)[3]
            tests[mode].append(d)
        for part,r in (("First",a),("Last",b)):
            for w,x,p,q in r[4]:
                yield [src,part,*r[:2],round(r[2],4),round(r[3],5),round(diff,5),
                       *[sum(z>=diff-1e-12 for z in tests[m]) for m in ("Sheets","Pages")],w,x,p,q]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/recipe-word-ends.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source part pairs hits base extra change sheets pages word next left right".split())
        wr.writerows(data)
    for part in ("First","Last"):
        allsets = []
        for src in ("ZL","IT","RF"):
            sub = [r for r in data if r[:2]==[src,part]]
            print(*sub[0][:9])
            allsets.append(set(tuple(r[-4:]) for r in sub))
        print(sorted(set.intersection(*allsets)))
