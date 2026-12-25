"""Are the less frequent words better at picking out direct copies?

    python tools/whole-rare.py sources/corpora SCRATCH
"""
from collections import Counter,defaultdict
import csv
import importlib
from pathlib import Path
import json
import sys

over=importlib.import_module("maker-overlap")
grid=over.grid
groups=["None","1 to 4","5 to 19","20 or more"]


def events(k,raw,paragraph=None):
    prev=None
    for j,(locus,words,sources) in enumerate(raw):
        b,bi=over.line(k,locus,words)
        if not b:
            continue
        if paragraph is not None:
            paragraph.update(words)
            assert all(z>0 for z,_,_,_ in sources)
        if prev:
            i,upper,a,ai=prev
            links={z:t for z,r,t,why in sources if r==i}
            for x,y in over.matches(a,b):
                if abs(x-y)>1:
                    continue
                u,r=ai[x]
                v,s=bi[y]
                if u!=ai[x+5][0] or v!=bi[y+5][0] or r!=s or upper[u]!=words[v]:
                    continue
                shifted=len(upper)>1 and v in links and (links[v]+1)%len(upper)==u
                yield upper[u],links.get(v)==u,shifted,u==v==0
        prev=j,words,b,bi


def band(n):
    return groups[int(n>=1)+int(n>=5)+int(n>=20)]


def main():
    folder=Path(sys.argv[2]).resolve()
    totals=defaultdict(Counter)
    old=[r for r in grid.read_tsv(grid.ROOT/"meaning/maker-whole.tsv") if r["kind"]=="One word"]
    for j,r in enumerate(old):
        seed=int(r["seed"])
        data=json.loads((folder/f"overlap-{seed}-{j%4}.txt.json").read_text(encoding="utf8"))["organ"]
        freq={k:Counter(w for _,words,_ in lines for w in words) for k,lines in data}
        allwords=Counter()
        for f in freq.values():
            allwords.update(f)
        seen=hits=0
        for p,raw in data:
            for word,hit,shift,_ in events(p,raw):
                n=allwords[word]-freq[p][word]
                name="Ordinary" if j%4 in (0,3) else r["version"]
                counts=totals[name,"Odd" if seed%2 else "Even",band(n)]
                counts.update({"seen":1,"direct":int(hit),"shift":int(shift)})
                seen+=1
                hits+=hit
        assert seen==int(r["matches"]) and hits==int(r["copies"])
    rows=[]
    for name in ["Ordinary","Favor the line above","No single word copies"]:
        for tag in ("Odd","Even"):
            for group in groups:
                c=totals[name,tag,group]
                share=round(100*c["direct"]/c["seen"],2) if c["seen"] else "No matches"
                rows.append([name,tag,group,c["seen"],c["direct"],share,c["shift"]])
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/whole-rare.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("writer set times count copies share shifted".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
