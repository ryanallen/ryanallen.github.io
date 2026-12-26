"""Can ordinary line breaking make a prediction of word sizes look successful?

    python tools/room-before-break.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import math
import numpy as np
from statistics import median

N=1000
BASE=[2+i/2 for i in range(12)]
MARGIN=45


def lines(words,draw,rule):
    start=0
    for _ in range(16):
        width=0
        end=start
        while end<len(draw):
            total=width+draw[end]+int(end>start)
            if rule=="Ten" and end==start+10:
                break
            if rule!="Ten" and end>start and total>MARGIN:
                break
            width=total
            end+=1
        assert start<end<len(draw)
        ratio=MARGIN/width if rule=="Fit" else 1
        yield [(words[i],draw[i]*ratio) for i in range(start,end)],ratio
        start=end


def check(rows,known):
    if min(len(v) for v,g in rows[-2:])<5:
        return
    pool=defaultdict(list)
    gaps=[]
    for row,gap in rows[:-2]:
        gaps.extend([gap]*(len(row)-1))
        for w,x in row:
            pool[w].append(x)
    typical=[median(pool[i]) if not known and pool[i] else b for i,b in enumerate(BASE)]
    gap=1 if known else median(gaps)
    def read(row):
        usual=sum(typical[w] for w,x in row)+gap*(len(row)-1)
        other=median([math.log(x/typical[w]) for w,x in row[1:-1]])
        return math.log(MARGIN/usual),other
    a,b=read(rows[-2][0])
    c,d=read(rows[-1][0])
    if abs(a-c)<1e-10:
        return
    score=.5 if abs(b-d)<1e-10 else float((a>c)==(b>d))
    return abs(a-c)>math.log(1.1),score


def main():
    rng=np.random.default_rng(452)
    probs=1/np.arange(1,13)
    groups=defaultdict(list)
    for noise in (.05,.1,.2):
        for _ in range(N):
            words=rng.choice(12,512,p=probs/probs.sum())
            draw=(np.array(BASE)[words]*np.exp(rng.normal(0,noise,len(words)))).tolist()
            for rule in ("Ten","Wrap","Fit"):
                rows=list(lines(words,draw,rule))
                for known in (True,False):
                    result=check(rows,known)
                    if result is not None:
                        big,score=result
                        for name in ("All","Over 10%" if big else "Up to 10%"):
                            groups[noise,rule,"Known" if known else "Estimated",name].append(score)
    out=[]
    for key,vals in groups.items():
        values=np.array(vals)
        wins=(values==1).sum()
        ties=(values==.5).sum()
        trades=rng.binomial(len(vals)-ties,.5,5000)+.5*ties
        row=[*key,N,len(vals),wins,ties,values.mean(),*np.quantile(trades/len(vals),[.025,.5,.975]),
             5000,sum(trades>=values.sum())]
        out.append([round(float(x),6) if isinstance(x,float) else x for x in row])
        if key[3]!="Up to 10%":
            print(*out[-1])
    with (grid.ROOT/"meaning/room-before-break.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("noise rule widths group pages pairs wins ties score low mid high tries above".split())
        w.writerows(out)
    print(len(out))


if __name__=="__main__":
    main()
