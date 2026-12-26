"""How often do four words before an instruction cross a recipe boundary?

    python tools/note-before.py sources/corpora
"""
import importlib
import csv
import numpy as np
from collections import Counter, defaultdict
import re

nim=importlib.import_module("note-so-nim")
N=5000
phrases=["nu spricht","spricht dioscorides","so ist er gerecht","er gerecht","amen","ave maria"]


def extract():
    for path in sorted((nim.ROOT/"sources/corpora/corema").rglob("*.xml")):
        body=nim.ET.parse(path).find(".//{*}body")
        num=0
        for block,ab in enumerate(body.findall("./{*}ab")):
            recipes=[nim.words(s) for s in ab.findall("./{*}seg")]
            totals=np.cumsum([0]+list(map(len,recipes)))
            edges=set(totals[1:-1])-{0,totals[-1]}
            prev=[]
            for k,w in enumerate(recipes):
                num+=1
                lead=nim.opening(w)
                if lead and not any(re.match("[pb]als[ae]",t) for t in w+prev[-10:]):
                    want,so,i=lead
                    at=i-int(so)
                    before=prev+w[:at]
                    if at>=2 and len(before)>=4:
                        window=before[-4:]
                        seq=" ".join(before[-10:]).split()
                        hits=[p for p in phrases if " "+p+" " in " "+" ".join(seq)+" "]
                        pos=totals[k]+at
                        flags=[pos-j in edges for j in (3,2,1)]
                        assert flags==[at==3,at==2,False]
                        yield (path.stem,block,totals[-1]-1,len(edges)),pos,(
                            "So" if so else "Take",path.stem,num,at,
                            " ".join(window[:2])," ".join(window[2:])," ".join(w[at:i+4]),
                            "Previous" if at==2 else "Split" if at==3 else "Inside",
                            int(len(seq)==10),", ".join(hits) or "-")
                prev=w


def rows():
    rng=np.random.default_rng(130)
    data=list(extract())
    for _,_,r in data:
        if r[3]<=4 or r[9]!="-":
            yield list(r)+["-"]*6
    for case in ("So","Take"):
        by=defaultdict(list)
        obs=Counter()
        matches=Counter()
        for book,pos,r in data:
            if r[0]!=case:
                continue
            by[book].append(pos)
            obs[r[7]]+=1
            obs["Four"]+=r[3]==4
            obs["Ten"]+=r[8]
            if r[8]:
                matches.update(r[9].split(", "))
        m=sum(map(len,by.values()))
        sims={name:np.zeros(N,int) for name in ("Inside","Previous","Split")}
        for (_,_,length,count),positions in by.items():
            if count:
                cuts=rng.hypergeometric(count,length-count,3*len(positions),size=N)
                assert len(set(x-j for x in positions for j in [1,2,3]))==3*len(positions)
                # Conditional on how many of the inside gaps were selected,
                # place those breaks uniformly across all tested gaps.
                u=rng.random((N,len(positions)*3))
                ranks=np.argsort(np.argsort(u,axis=1),axis=1)
                gaps=(ranks<cuts[:,None]).reshape(N,len(positions),3)
                sims["Inside"]+=(~gaps.any(axis=2)).sum(axis=1)
                sims["Previous"]+=(gaps[:,:,1]&~gaps[:,:,0]).sum(axis=1)
                sims["Split"]+=(gaps[:,:,2]&~gaps[:,:,1]&~gaps[:,:,0]).sum(axis=1)
            else:
                sims["Inside"]+=len(positions)
        for name,v in sims.items():
            yield [case,"All"]+["-"]*5+[name,"-","-",m,obs[name],N,*np.quantile(v,[.025,.975]),sum(v>=obs[name])]
        yield [case,"All"]+["-"]*5+["Four","-","-",m,obs["Four"]]+["-"]*4
        for phrase in phrases:
            yield [case,"All"]+["-"]*5+["Search",1,phrase,obs["Ten"],matches[phrase]]+["-"]*4


def main():
    with (nim.ROOT/"meaning/note-before.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("rule book recipe before pair last instruction boundary ten phrase total found tries low high above".split())
        for r in rows():
            assert len(r)==16
            w.writerow(r)
            if r[1]=="All" or r[0]=="So" and r[7]=="Previous":
                print(*r)


if __name__=="__main__":
    main()
