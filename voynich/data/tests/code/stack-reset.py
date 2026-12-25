"""Can a change that lasts for two lines tell how a pair was written?

    python tools/stack-reset.py sources/corpora
"""
from collections import Counter
import csv
import grid
import random


def copy(original,changed,at,reverse=False):
    lines=[original]*24
    first,second=(at+1,at) if reverse else (at,at+1)
    lines[first]=changed
    lines[second]=lines[first]
    return lines


def paired(original,changed,at,phase):
    starts=[original]*24
    for j in range(phase,23,2):
        word=changed if j<=at<=j+1 else original
        starts[j:j+2]=[word,word]
    return starts


def mismatch(lines,phase):
    return sum(lines[i]!=lines[i+1] for i in range(phase,23,2))


def main():
    rng=random.Random(222)
    rows=[]
    for label in ("Odd","Even","Either"):
        counts=Counter()
        for _ in range(1000):
            base="".join(rng.choices("abcdef",k=6))
            j=rng.randrange(6)
            edit=base[:j]+rng.choice("abcdef".replace(base[j],""))+base[j+1:]
            assert sum(a!=b for a,b in zip(base,edit))==1
            at=rng.choice([i for i in range(2,21) if label=="Either" or i%2==(label=="Even")])
            body=["".join(rng.choices("abcdef",k=35)) for _ in range(24)]
            direct=copy(base,edit,at)
            assert direct[at-1:at+3]==[base,edit,edit,base]
            target=list(zip(direct,body))
            for name,starts in [("From above",direct),("From below",copy(base,edit,at,True)),
                                ("Odd pairs",paired(base,edit,at,0)),("Even pairs",paired(base,edit,at,1)),
                                ("Pairs start with the change",paired(base,edit,at,at%2)),
                                ("Single change",[edit if i==at else base for i in range(24)])]:
                lines=list(zip(starts,body))
                a,b=mismatch(starts,0),mismatch(starts,1)
                for k,n in enumerate((1,lines==target,sum(x==y for x,y in zip(lines,target)),
                                      a>0,b>0,min(a,b)>0)):
                    counts[name,k]+=int(n)
        for name in dict.fromkeys(n for n,k in counts):
            row=[label,name,*[counts[name,k] for k in range(6)]]
            if name in ("From below","Pairs start with the change"):
                assert row[3:5]==[1000,24000]
            rows.append(row)
            print(*row)
    with (grid.ROOT/"meaning/stack-reset.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("start rule pages same lines odd even both".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
