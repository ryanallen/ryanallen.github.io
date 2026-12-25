"""How much do the second look and the repeated spellings matter?

    python tools/rs-again.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import grid

foot = importlib.import_module("rs-foot")


def score(label, pairs, views, look):
    groups = defaultdict(int)
    forward = backward = same = skipped = 0
    for h,a,b in pairs:
        code = views[a][look]+views[b][look]
        if "x" in code:
            skipped += 1
        elif code[0]==code[1]:
            same += 1
        else:
            forward += code=="du"
            backward += code=="ud"
            groups[a[-1][:-1]] += 1 if code=="du" else -1
    # Swap all labels within one spelling together, including across hands.
    hist = {0:1}
    for step in groups.values():
        trial = defaultdict(int)
        for k,n in hist.items():
            trial[k+step]+=n
            trial[k-step]+=n
        hist=trial
    high=sum(n for k,n in hist.items() if k>=forward-backward)
    return [label,len(pairs),forward,backward,same,skipped,len(groups),high,sum(hist.values())]


def main():
    pairs,order=foot.sample()
    views=defaultdict(list)
    for v,g in zip(order,foot.grades):
        views[v].append(g)
    one={}
    for h,a,b in pairs:
        one.setdefault((h,a[-1]),(h,a,b))
    together=[(h,a,b) for h,a,b in pairs if a[0]==b[0]]
    rows=[]
    for label,group in [("All",pairs),("One per spelling per hand",list(one.values())),
                        ("Same page",together)]:
        for look,tag in [(0,"first"),(-1,"last")]:
            rows.append(score(label+", "+tag,group,views,look))
    assert rows[0][1:6]==[63,39,0,13,11]
    print(*rows,sep="\n")
    print("Same pages",[(a[1],b[1],a[-1]) for h,a,b in together])
    print("Disagree",[(v[1],v[-1],g) for v,g in views.items() if len(set(g))>1])
    with (grid.ROOT/"meaning/rs-again.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("which count yes reverse same miss types high ways".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
