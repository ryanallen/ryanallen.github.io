"""Do openings in one sample predict openings in a separate sample?

    python tools/first-across.py sources/corpora SCRATCH
"""
from collections import Counter,defaultdict
import csv
import importlib
from pathlib import Path
import sys
import numpy as np
import grid

swap=importlib.import_module("first-swap")
stack=importlib.import_module("stack-check")


def texts(folder):
    for tag,v,(by,_) in swap.sources(folder):
        group=[{k:[row[2] for row in data] for k,data in by.items() if swap.hands[k]==h}
               for h in ("2","3")]
        yield tag,v,group,swap.spell
    for file in sorted((grid.ROOT/"sources/corpora/rem").glob("*.xml")):
        title,pages=stack.german(file,True)
        if len(pages)>=10:
            cols=pages[:68]
            cut=len(cols)//2
            yield title.rsplit(" ",1)[0],file.stem,[dict(enumerate(t)) for t in (cols[:cut],cols[cut:])],tuple


def learn(sample):
    start=Counter()
    total=Counter()
    for page in sample.values():
        for row in page:
            if row:
                start[row[0]]+=1
                total.update(row)
    return {w:start[w]/n for w,n in total.items() if swap.nb.clean(w)}


def compare(score,target,spell,match,rng,draws):
    actual=expected=0.
    moved=np.zeros(draws)
    eligible=used=0
    for page in target.values():
        groups=defaultdict(list)
        for row in page:
            for i,w in enumerate(row):
                if w in score:
                    s=spell(w)
                    groups[len(s),s[0] if match else ""].append((i==0,score[w]))
                    eligible+=int(i==0)
        for items in groups.values():
            h=sum(a for a,b in items)
            if not h or len(items)==h or len(set(b for a,b in items))==1:
                continue
            used+=h
            actual+=sum(b for a,b in items if a)
            v=np.array([b for a,b in items])
            expected+=h*v.mean()
            if h==1:
                moved+=rng.choice(v,size=draws)
            else:
                idx=rng.random((draws,len(v))).argpartition(h-1,axis=1)[:,:h]
                moved+=v[idx].sum(axis=1)
    if not used:
        return [eligible,0,"None","None","None","None"]
    return [eligible,used,*[round(100*f/used,4) for f in (actual,expected,actual-expected)],
            int(np.sum(moved>=actual-1e-8))]


def main():
    rng=np.random.default_rng(271)
    out=[]
    for tag,v,group,spell in texts(Path(sys.argv[2])):
        for i in (0,1):
            score=learn(group[i])
            german=spell is tuple
            direction=(["First to last","Last to first"] if german else ["2 to 3","3 to 2"])[i]
            for match in (False,True):
                row=[tag,v,direction,"Yes" if match else "No",
                     *compare(score,group[1-i],spell,match,rng,1000)]
                out.append(row)
                if tag in ("IT","RF","ZL") and v=="Join":
                    print(*row)
    for family in ["Usual B","Another usual B","German prose","German verse"]:
        for mode in ("Yes","No"):
            sample=[r for r in out if r[0]==family and r[3]==mode and r[-2]!="None"]
            if sample:
                print(family,mode,len(sample),sum(r[-2]>0 for r in sample),sum(r[-1]<50 for r in sample),
                      round(np.median([r[-2] for r in sample]),3))
    with (grid.ROOT/"meaning/first-across.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("text book direction match eligible used actual expected extra high".split())
        w.writerows(out)
    print(len(out))


if __name__=="__main__":
    main()
