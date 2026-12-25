"""Which unlike pairs have the same two readings in three copies?

    python tools/rs-three.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
from itertools import combinations
import numpy as np

noise=importlib.import_module("rs-noise")


def groups():
    by=defaultdict(list)
    for p,k,i,h,a,b,c in noise.rs.locations():
        by[p,a[:-1]].append((k,i,h,a,b,c))
    return {key:v for key,v in by.items() if len(v)>1}


def tally(group):
    copies=["".join(r[j][-1] for r in group) for j in (3,4,5)]
    counts=[w.count("r")*w.count("s") for w in copies]
    agree=reverse=0
    for a,b in combinations(range(len(group)),2):
        pairs=[w[a]+w[b] for w in copies]
        if pairs[0][0]==pairs[0][1]:
            continue
        agree+=len(set(pairs))==1
        reverse+=any(t==pairs[0][::-1] for t in pairs[1:])
    return [*copies,*counts,agree,reverse]


def simulate(lengths):
    # Compare three independently noisy copies of one spelling with a
    # single noisy copy reused twice. All true endings are identical per group.
    rng=np.random.default_rng(335)
    sizes=np.array(lengths)
    starts=np.cumsum(sizes)-sizes
    for rate in (2/514,4/27):
        a,b,c=[rng.random((10000,int(sizes.sum())))<rate for _ in range(3)]
        count=lambda flag:np.add.reduceat(flag,starts,axis=1)
        shared=(count(a)*count(~a)).sum(axis=1)
        independent=(count(a&b&c)*count(~a&~b&~c)).sum(axis=1)
        for tag,v in (("Reused",shared),("Independent",independent)):
            print(round(rate,5),tag,v.mean(),int((v>=1).sum()))


def main():
    rows=[]
    lengths=[]
    for (p,stem),group in sorted(groups().items()):
        locs=" / ".join(f"{x[0]} word {x[1]}" for x in group)
        rows.append([p,stem,len(group),locs,*tally(group)])
        lengths.append(len(group))
    assert [sum(r[i] for r in rows) for i in range(7,10)]==[31,29,28]
    for label,part in (("All",rows),("Twice",[r for r in rows if r[2]==2]),("More",[r for r in rows if r[2]>2])):
        print(label,len(part),[sum(r[i] for r in part) for i in range(7,12)],
              [sum(r[i]>0 for r in part) for i in range(7,12)],
              len({r[0] for r in part if r[10]}))
    print("Changed",[(r[0],r[1],r[4:]) for r in rows if r[7] and r[10]!=r[7]])
    simulate(lengths)
    with (grid.ROOT/"meaning/rs-three.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page stem n places zl it rf first second third same reverse".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
