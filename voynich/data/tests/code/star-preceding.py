"""Check the neighboring words without requiring three clear words in a row."""
from collections import Counter,defaultdict
import csv
import importlib
import random

import grid

trade = importlib.import_module("star-trade-double")
sites = trade.near.sites
w = sites.word
target = trade.near.target


def full():
    t,words,_ = sites.other.around.warm.long.layout()
    gaps = sites.other.around.check.marks(t,words)
    names = {l for p,ls in zip(t["pages"],t["lines"],strict=True) if p[4]=="stars"
             for _,_,_,_,l in ls if (p[0],l) not in gaps}
    for key,space,lines in sites.readings.copies(names):
        assert names==lines.keys()
        yield key,space,lines


def possible(lines):
    for line,a in sorted(lines.items()):
        for i,u in enumerate(a):
            if i==0 or u!=w or a[i-1]==w or not a[i-1].isalpha():
                continue
            nxt = a[i+1] if i+1<len(a) else ""
            state = "Double" if nxt==w else ("Single" if not nxt or nxt.isalpha() else "Unsure")
            yield line,i,a[i-1],state


def measure(lines,seed=702000):
    groups = defaultdict(list)
    cases = list(possible(lines))
    uncertain = 0
    hits = Counter()
    for line,i,prev,state in cases:
        if state=="Unsure":
            uncertain += 1
            continue
        groups[line.split(".")[0]].append(prev)
        if state=="Double":
            hits[line.split(".")[0]] += 1
    before = Counter(a for line,i,a,state in cases if state=="Double")
    single = Counter(a for line,i,a,state in cases if state=="Single")
    rng = random.Random(seed)
    direct = peak = 0
    for _ in range(9999):
        c = Counter(a for p,k in hits.items() for a in rng.sample(groups[p],k))
        direct += c[target]>=before[target]
        peak += max(c.values())>=max(before.values())
    return [sum(before.values()),before[target],sum(single.values()),single[target],uncertain,
            max(before.values()),direct,peak]


def rows():
    earlier = {}
    for key,space,pages,_,_ in sites.sources():
        earlier[key,space] = [line for p,line,x,y,t in trade.runs(pages) if x==target]
    compare = sorted(earlier["ZL","Closed"])
    assert len(compare)==len(set(compare))==14
    for key,space,lines in full():
        counts = measure(lines)
        print(key,space,*counts)
        seen = defaultdict(list)
        for line,i,prev,state in possible(lines):
            if prev==target:
                seen[line].append(state)
        for line in compare:
            a = lines[line]
            in_old = int(line in earlier[key,space])
            found = " ".join(seen[line]) or "Missing"
            if not in_old:
                print(line,found," ".join(a))
            yield [key,space,line,in_old,found,*counts," ".join(a)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-preceding.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces line old status doubles before singles prior unsure high direct peak words".split())
        wr.writerows(data)
    print(len(data))
