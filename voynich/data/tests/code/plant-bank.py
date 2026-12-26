"""Fit short spellings from all the other working sheets without listing favorites."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import random

import grid
import numpy as np

halves = importlib.import_module("plant-halves")
clips = halves.final.clips
ends = clips.ends
rules = ["Usual","Picture","End","Mixed"]


def places(t,w):
    rows = defaultdict(list)
    for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True):
        for n,_,_,g,l in ls:
            for i in range(1,n):
                k = p[0],l,i
                if k in w:
                    rows[p[0]].append((p[1],k,2 if i==n-1 else int(i+1 in g)))
    return rows


def train(by,w,place,rng=None):
    whole = [Counter() for _ in range(3)]
    sheets = defaultdict(lambda:[Counter() for _ in range(3)])
    for page in by.values():
        loc = [g for _,_,g in page]
        if rng is not None:
            rng.shuffle(loc)
        for (s,k,_),g in zip(page,loc,strict=True):
            word = w[k] if len(clips.signs(w[k]))<=2 else "*"
            sheets[s][g][word] += 1
            whole[g][word] += 1
    bank = {}
    for s,part in sheets.items():
        a,b = whole[place]-part[place],whole[0]-part[0]
        weights = {u:a[u]*sum(b.values())-b[u]*sum(a.values()) for u in sorted(a) if u!="*"}
        choices = [u for u in weights if weights[u]>0]
        assert choices
        bank[s] = choices,[weights[u] for u in choices]
    return bank


def rows():
    t,w,_ = ends.visitor.context()
    by = places(t,w)
    near = [(s,k) for page in by.values() for s,k,g in page if g==1]
    assert len(near)==378
    ref = clips.inventory(w[k] for _,k in near)
    vocab = set(w.values())
    def score(rule,seed,ws):
        c = clips.inventory(ws)
        a,b = ref.copy(),c.copy()
        for z in [a,b]:
            z["*"] += z.pop("dy",0)+z.pop("sy",0)
        return [rule,seed,sum((c-ref).values()),sum((b-a).values()),378-c["*"],
                c["dy"],c["sy"],sum(n for u,n in c.items() if u!="*" and u not in vocab),
                round(sum(len(clips.signs(u)) for u in ws)/len(ws),6)]
    yield score("Book",0,[w[k] for _,k in near])
    pic,end = train(by,w,1),train(by,w,2)
    def trial(seed):
        fake = ends.warm.generate(dict(t,on=False),seed,"Usual",w,ends.code)
        old = [fake[k] for _,k in near]
        rng = random.Random(seed)
        picks = [i for i,u in enumerate(old) if len(clips.signs(u))>2 and rng.random()<1/16]
        out = [score("Usual",seed,old)]
        for name,bank in zip(rules[1:],(pic,end,train(by,w,1,random.Random(seed+1))),strict=True):
            ws = old.copy()
            draw = random.Random(seed+2)
            for i in picks:
                options,weights = bank[near[i][0]]
                ws[i] = draw.choices(options,weights)[0]
            out.append(score(name,seed,ws))
        return out
    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(trial,[627000+100*i for i in range(16)]):
            yield from batch


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-bank.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed all rest tiny dy sy unseen length".split())
        wr.writerows(data)
    print(data[0])
    groups = [np.array([row[2:] for row in data[1+i::4]]) for i in range(4)]
    for name,x in zip(rules,groups,strict=True):
        print(name,x.mean(0).round(5),[int(sum(x[:,0]<z[:,0])) for z in groups])
