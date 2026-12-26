"""Try borrowing the first or last signs already written on a made-up page."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import random

import grid
import numpy as np

halves = importlib.import_module("plant-halves")
clips = halves.final.clips
ends = clips.ends
rules = ["Usual","Start","End","SeenStart","SeenEnd"]


def rows():
    t,w,_ = ends.visitor.context()
    keys,_ = halves.places(t,w)
    near = {k for group in keys for k in group}
    vocab = set(w.values())
    ref = clips.inventory(w[k] for k in near)

    def score(rule,seed,edits,ws):
        assert len(ws)==378
        c = clips.inventory(ws)
        d = c.copy()
        a = ref.copy()
        for q in (d,a):
            q["*"] += q.pop("dy",0)+q.pop("sy",0)
        return [rule,seed,edits,sum((c-ref).values()),sum((d-a).values()),378-c["*"],
                c["dy"],c["sy"],sum(n for k,n in c.items() if k!="*" and k not in vocab),
                round(sum(len(clips.signs(u)) for u in ws)/len(ws),6)]
    yield score("Book",0,0,[w[k] for k in near])

    def trial(seed):
        words = ends.warm.generate(dict(t,on=False),seed,"Usual",w,ends.code)
        rng = random.Random(seed)
        edits = Counter()
        out = {r:[] for r in rules}
        for page,ls in zip(t["pages"][2:],t["lines"][2:],strict=True):
            previous = set()
            long = []
            for n,_,_,_,l in ls:
                for i in range(n):
                    k = page[0],l,i
                    if k not in words:
                        continue
                    u = words[k]
                    v = clips.signs(u)
                    if k in near:
                        attempt = len(v)>2 and rng.random()<1/16
                        size,pick = (1 if rng.random()<.25 else 2),rng.random()
                        for r in rules:
                            x = u
                            if attempt and r!="Usual":
                                candidates = ["".join(z[:size] if r.endswith("Start") else z[-size:]) for z in long]
                                if r.startswith("Seen"):
                                    candidates = [c for c in candidates if c in previous]
                                if candidates:
                                    x = candidates[int(pick*len(candidates))]
                                    edits[r] += 1
                            out[r].append(x)
                    previous.add(u)
                    if len(v)>2:
                        long.append(v)
        return [score(r,seed,edits[r],out[r]) for r in rules]
    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(trial,[624000+100*j for j in range(16)]):
            yield from batch


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-bits.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed edits all rest tiny dy sy unseen length".split())
        wr.writerows(data)
    print(data[0])
    usual = np.array([row[3] for row in data[1::5]])
    for i,r in enumerate(rules):
        x = np.array([row[2:] for row in data[1+i::5]])
        print(r,x.mean(0).round(4),sum(x[:,1]<usual))
