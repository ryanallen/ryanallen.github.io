"""Can a habit for adding one of two marks to nonsensical shapes predict new marks?"""
from collections import Counter
import csv
import importlib
import numpy as np

blind = importlib.import_module("blind-initial")


def sample(files):
    groups, shares, counts = [], [], {}
    for doc,ws in enumerate(files.values()):
        totals = Counter(w[0] for w in ws if w[0] in "pb")
        shares.append(totals["p"]/max(1,sum(totals.values())))
        for w in ws:
            if w[0] in "pb":
                j = counts.setdefault(w[1:],len(counts))
                groups.append((doc,j,1 if w[0]=="p" else -1))
    doc,tail,mark=np.array(groups).T
    pairs,pos=np.unique(np.column_stack((doc,tail)),axis=0,return_inverse=True)
    return pairs.T, np.sign(np.bincount(pos.ravel(),mark)), np.array(shares)


def score(doc,tail,sign):
    both=(np.bincount(tail,sign>0)>0)&(np.bincount(tail,sign<0)>0)
    good=both[tail] & (sign!=0)
    used=good & (np.bincount(doc,good)[doc]>1)
    other=np.bincount(doc,sign*good)[doc]-sign
    hits=.5*(1+sign*np.sign(other))
    a,b=[hits[used & (sign==v)] for v in (1,-1)]
    return [int(both.sum()),len(set(doc[used])),len(a),len(b),
            round(50*(a.mean()+b.mean()),4)]


def rows():
    files=blind.read()
    (doc,tail),actual,p=sample(files)
    observed=score(doc,tail,actual)
    ref=next(blind.test(files,"p","b",0))
    assert observed[:4]==[ref[1],ref[3],ref[4],ref[6]]
    assert abs(observed[-1]-float(ref[-1]))<=.00051
    yield ["German",0,*observed]
    rng=np.random.default_rng(122)
    for j in range(1,101):
        u=rng.random(len(doc))
        biased=rng.choice([.2,.8],size=len(p))
        for rule,prob in [("Fair",.5),("Four in five",biased[doc]),("Book rates",p[doc])]:
            marks=np.where(u<prob,1,-1)
            yield [rule,j,*score(doc,tail,marks)]


if __name__=="__main__":
    d=np.array([0,0,1,1])
    t=np.array([0,1,0,1])
    assert score(d,t,np.array([1,1,-1,-1]))[-1]==100
    assert score(d,t,np.array([1,-1,-1,1]))[-1]==0
    data=list(rows())
    print(data[0])
    for rule in ("Fair","Four in five","Book rates"):
        scores=np.array([r[-1] for r in data if r[0]==rule])
        print(rule,scores.min(),scores.mean(),scores.max(),sum(scores>=data[0][-1]))
    with (blind.initials.ROOT/"meaning/marks-voice.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule trial shapes files first second rate".split())
        wr.writerows(data)
