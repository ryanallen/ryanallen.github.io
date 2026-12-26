"""Keep doubles inside a written line and let the mixes choose any spelling."""
from collections import defaultdict
import csv
import numpy as np
import grid
import texts_all

def copies():
    ids = {r["page"]:r["sheet"] for r in texts_all.R if r["sheet"].startswith("T")}
    assert len(ids)==15
    for src in ("ZL","IT","RF"):
        pages = {p:[] for p in ids}
        for r in texts_all.copy(src):
            if r["page"] in pages:
                pages[r["page"]].append(r["w"])
        yield src,pages


def test(pages,length,mode="Last",n=999):
    vocab = sorted({w for lines in pages.values() for ws in lines for w in ws}|{"ar"})
    ix = {w:i for i,w in enumerate(vocab)}
    rng = np.random.default_rng(844)
    counts = np.zeros((n+1,len(vocab)),np.int16)
    found = defaultdict(list)
    for p,lines in pages.items():
        size = sum(map(len,lines))
        i = 0
        hit = np.zeros(counts.shape,bool)
        for row,ws in enumerate(lines,1):
            lo = max(0,size-length-i) if mode=="Last" else 0
            hi = len(ws) if mode=="Last" else max(0,length-i)
            i += len(ws)
            sub = ws[lo:hi]
            if len(sub)<2:
                continue
            x = np.array([ix[w] for w in sub])
            a = np.vstack((x,x[rng.random((n,len(x))).argsort(axis=1)]))
            k,j = np.nonzero(a[:,1:]==a[:,:-1])
            hit[k,a[k,j]] = True
            for place in j[k==0]:
                found[sub[place]].append(f"{p}.{row}.{1+lo+place}")
        counts += hit
    high = counts.max(axis=1)
    for w in sorted(set(found)|{"ar"}):
        v = counts[:,ix[w]]
        yield [w,int(v[0]),int(high[0]),round(float(v[1:].mean()),4),int((v[1:]>=v[0]).sum()),
               int((high[1:]>=v[0]).sum())," ".join(found[w]) or "-"]


if __name__=="__main__":
    rows = [[src,part,*r] for src,pages in copies() for part,limit in (("Last",160),("Whole",10000))
            for r in test(pages,limit)]
    with (grid.ROOT/"meaning/recipe-word-lines.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source part word pages most base same any places".split())
        wr.writerows(rows)
    for r in rows:
        if r[2]=="ar" or r[3]==r[4]:
            print(*r)
