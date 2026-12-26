"""Score only switches eligible in both texts where at least one word changed."""
from collections import defaultdict
import csv
import importlib
import itertools
import random

import grid
import numpy as np

mixed = importlib.import_module("plant-shuffled")


def setup(t,w):
    _,_,edges = mixed.clear.direction.layouts(t,w)
    keys = mixed.layout(t,w)
    selected = set(keys)
    line_names = {k[:2] for k in keys}
    parts = defaultdict(list)
    for s,x,y in edges:
        if x in selected:
            assert y in selected
            parts[x[:2]].append((x,y))
    choices = []
    for p,ls in zip(t["pages"][2:],t["lines"][2:],strict=True):
        lines = [(p[0],r[-1]) for r in ls if (p[0],r[-1]) in line_names]
        for a,b in zip(lines[::2],lines[1::2],strict=True):
            choices.append((p[1],[x+y for x,y in itertools.product(parts[a],parts[b])]))
    assert len(choices)==284
    signs = {u:mixed.signs(u) for u in set(w.values())}
    def eligible(a,b,c,d):
        if len({a,b,c,d})!=4:
            return False
        return ((len(signs[a])>=2 and signs[a][-2:]==signs[c][-2:]) or
                (len(signs[b])>=2 and signs[b][:2]==signs[d][:2]))
    def outline(k):
        a = signs[w[k]]
        return k[0],a[0],a[-1],len(a)
    def witnesses(words):
        matches = defaultdict(set)
        for s,x,y in edges:
            matches[words[x],words[y]].add(s)
        return matches
    def compare(first,second):
        aa,bb = witnesses(first),witnesses(second)
        def gain(index,s,a,b,c,d):
            def h(x,y):
                group = index.get((x,y))
                return int(bool(group) and (len(group)>1 or s not in group))
            return h(a,b)+h(c,d)-h(a,d)-h(c,b)
        scores = []
        count = 0
        for s,items in choices:
            u,v,n = 0,0,0
            for x,y,z,r in items:
                left = first[x],first[y],first[z],first[r]
                right = second[x],second[y],second[z],second[r]
                if left!=right and eligible(*left) and eligible(*right):
                    u += gain(aa,s,*left)
                    v += gain(bb,s,*right)
                    n += 1
            if n:
                count += n
                scores.append((u/n,v/n))
        a,b = 50*np.mean(scores,axis=0)
        return [len(scores),count,round(a,6),round(b,6),round(a-b,6)]
    assert sum(eligible(*(w[k] for k in item)) for _,items in choices for item in items)==920
    return keys,outline,compare


def rows():
    t,w,_ = mixed.clear.direction.ends.visitor.context()
    keys,outline,compare = setup(t,w)
    for rule in ("Ends","Length"):
        bins = defaultdict(list)
        for k in keys:
            bins[outline(k)[:3 if rule=="Ends" else 4]].append(k)
        def permutation(seed):
            rng = random.Random(seed)
            out = {}
            for slots in bins.values():
                bag = list(slots)
                rng.shuffle(bag)
                out.update(zip(slots,bag,strict=True))
            return out
        def apply(words,order):
            return words | {k:words[h] for k,h in order.items()}
        for seed in range(649001,649100):
            perm = permutation(seed)
            fake = apply(w,permutation(seed+1000))
            for name,words in (("Book",w),("Mixed",fake)):
                yield [rule,seed,name,*compare(words,apply(words,perm))]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-moved.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed text blocks choices first second difference".split())
        wr.writerows(data)
    for rule in ("Ends","Length"):
        for name in ("Book","Mixed"):
            a = np.array([r[3:] for r in data if r[0]==rule and r[2]==name])
            print(rule,name,a.mean(0).round(6),sum(a[:,-1]>0),sum(a[:,-1]==0))
