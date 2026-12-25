"""Compare the one-sign and two-sign averages on the identical set of openings.

    python tools/first-choice.py sources/corpora SCRATCH
"""
from collections import defaultdict
import csv
import importlib
from statistics import mean,median
from pathlib import Path
import sys
import grid
across=importlib.import_module("first-across")


def compare(score,target,spell):
    kept=[]
    lost=[]
    for page in target.values():
        one=defaultdict(list)
        two=defaultdict(list)
        starts=[]
        for words in page:
            for i,w in enumerate(words):
                if w not in score:
                    continue
                s=spell(w)
                a=len(s),s[0]
                b=len(s),s[:2]
                one[a].append((i,score[w]))
                two[b].append((i,score[w]))
                if i==0:
                    starts.append((score[w],a,b))
        def usable(vals):
            return any(i for i,v in vals) and len({v for i,v in vals})>1
        for v,a,b in starts:
            if not usable(one[a]):
                continue
            wide=mean(t for i,t in one[a])
            if usable(two[b]):
                kept.append((v,wide,mean(t for i,t in two[b])))
            else:
                lost.append(v-wide)
    def points(vals):
        return round(100*mean(vals),4) if vals else "None"
    return [len(kept),len(lost),points([a for a,b,c in kept]),points([b for a,b,c in kept]),
            points([c for a,b,c in kept]),points([a-b for a,b,c in kept]),points([a-c for a,b,c in kept]),
            points(lost),points([a-b for a,b,c in kept]+lost)]


def main():
    lookup={}
    for filename in ["first-across","first-two"]:
        for r in grid.read_tsv(grid.ROOT/f"meaning/{filename}.tsv"):
            if r.get("position","Opening")=="Opening" and r.get("match","Yes")=="Yes" and r.get("last","No")=="No":
                lookup[filename,r["text"],r["book"],r["direction"]]=(int(r["used"]),r["extra"])
    rows=[]
    for tag,v,group,spell in across.texts(Path(sys.argv[2])):
        if v=="Split" and tag in ("RF","IT"):
            continue
        for i in (0,1):
            score=across.learn(group[i])
            direction=(["First to last","Last to first"] if spell is tuple else ["2 to 3","3 to 2"])[i]
            values=compare(score,group[1-i],spell)
            for f,n,delta in [("first-across",sum(values[:2]),values[-1]),("first-two",values[0],values[6])]:
                used,prior=lookup[f,tag,v,direction]
                assert n==used and (str(delta)==prior or abs(delta-float(prior))<.00011)
            rows.append([tag,v,direction,*values])
    print(*rows[:8],sep="\n")
    for family in ["Usual B","Another usual B","German prose","German verse"]:
        part=[r for r in rows if r[0]==family and r[3] and r[4]]
        print(family,len(part),[round(median(v),3) for v in zip(*(r[-4:] for r in part))],
              sum(r[-4]>r[-3] for r in part))
    with (grid.ROOT/"meaning/first-choice.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("text book direction kept lost score one two wide narrow dropped original".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
