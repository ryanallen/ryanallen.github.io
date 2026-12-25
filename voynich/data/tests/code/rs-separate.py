"""Count groups in each copy before requiring the same words in all three.

    python tools/rs-separate.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib
import numpy as np

vowel=importlib.import_module("rs-vowel")
rs=vowel.noise.rs


def copies():
    keys=rs.rs.readers.t.DEV
    sources=[grid.read_voynich(),rs.rs.readers.read("IT2a-n.txt",keys),rs.rs.readers.read("RF1b-e.txt",keys)]
    texts=[{r["locus"]:grid.words_of(r["body"],False) for r in rows if r["unit"]=="P" and not r["sequence"]}
           for rows in sources]
    for j,name in enumerate(("Zandbergen and Landini","Takahashi","Reference")):
        stages=[defaultdict(list) for _ in range(4)]
        for loc,ws in texts[j].items():
            page=loc.partition(".")[0]
            lines=[t.get(loc,[]) for t in texts]
            same=len({len(v) for v in lines})==1
            for i,w in enumerate(ws):
                if len(w)<2 or not w.isalpha() or w[-1] not in "rs":
                    continue
                stages[0][page].append(w)
                if not same:
                    continue
                stages[1][page].append(w)
                others=[v[i] for v in lines]
                if not all(x.isalpha() and x[-1] in "rs" and x[:-1]==w[:-1] for x in others):
                    continue
                stages[2][page].append(w)
                if len(set(others))==1:
                    stages[3][page].append(w)
        for stage,words in zip(("All","Same counts","Same except end","Agree"),stages):
            yield name,stage,[words[p] for p in sorted(words)]


def counts(pages):
    rng=np.random.default_rng(338)
    totals=Counter()
    actual=Counter()
    ending=Counter()
    trials=defaultdict(lambda:np.zeros(10000,dtype=int))
    for words in pages:
        ending.update(w[-2:] for w in words)
        places=defaultdict(list)
        groups=defaultdict(list)
        for i,w in enumerate(words):
            places[w[-2]].append(i)
            groups[w[:-1]].append(i)
        flags=np.array([w[-1]=="s" for w in words])
        values=vowel.shuffled(flags,places,rng)
        for stem,v in groups.items():
            if len(v)<2:
                continue
            key=stem[-1]
            totals[key]+=1
            actual[key]+=int(flags[v].any() and not flags[v].all())
            sub=values[:,v]
            trials[key]+=sub.any(axis=1)&~sub.all(axis=1)
    for key in ["All",*sorted(totals)]:
        if key=="All":
            a,b=sum(totals.values()),sum(actual.values())
            sims=sum(trials.values())
            r,s=[sum(n for w,n in ending.items() if w[-1]==ch) for ch in "rs"]
        else:
            a,b=totals[key],actual[key]
            r,s=ending[key+"r"],ending[key+"s"]
            sims=trials[key]
        lo,hi=np.quantile(sims,[.025,.975],method="inverted_cdf")
        yield [key,r,s,a,b,round(sims.mean(),4),lo,hi,int(sum(sims<=b)),int(sum(sims>=b))]


def main():
    vowel.tries=10000
    out=[]
    for name,stage,pages in copies():
        block=[[name,stage,*v] for v in counts(pages)]
        out.extend(block)
        print(*block[0])
        if stage=="All":
            print(*[r[2:8] for r in block if r[2] in "ao"])
        if stage=="Agree":
            assert block[0][5:7]==[208,18]
        if stage=="Same except end":
            assert block[0][3]+block[0][4]==1998
    with (grid.ROOT/"meaning/rs-separate.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy stage letter r s groups mixed expected low high fewer more".split())
        w.writerows(out)
    print(len(out))


if __name__=="__main__":
    main()
