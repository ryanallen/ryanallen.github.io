"""What can replace an opening if the choice reaches outside its page?

    python tools/first-pool.py sources/corpora SCRATCH
"""
import csv
from collections import Counter,defaultdict
from pathlib import Path
import sys
from statistics import mean,median
import grid
import importlib
across=importlib.import_module("first-across")


def compare(score,target,spell):
    wide=defaultdict(Counter)
    local=defaultdict(Counter)
    one=defaultdict(set)
    middle=set()
    openings=[]
    for p,page in target.items():
        for row in page:
            for i,w in enumerate(row):
                if w not in score:
                    continue
                s=spell(w)
                short=p,len(s),s[0]
                key=len(s),s[:2]
                one[short].add(score[w])
                local[p,key][w]+=1
                wide[key][w]+=1
                if i:
                    middle.add((p,key))
                    middle.add(short)
                else:
                    openings.append((p,w,short,key))
    reasons=Counter()
    diff=[]
    for p,w,short,key in openings:
        if short not in middle or len(one[short])==1:
            continue
        here=local[p,key]
        if len(here)==1:
            reasons["word"]+=1
        elif (p,key) not in middle:
            reasons["all"]+=1
        elif len({score[v] for v in here})==1:
            reasons["score"]+=1
        else:
            continue
        others=wide[key]-here
        if others:
            reasons["matched"]+=1
        if any(t!=w for t in others):
            reasons["different"]+=1
        if any(score[v]!=score[w] for v in others):
            diff.append(score[w]-sum(score[v]*n for v,n in others.items())/sum(others.values()))
    scores=[reasons[k] for k in ("word","all","score","matched","different")]
    return [*scores,len(diff),round(100*mean(diff),4) if diff else "None"]


def main():
    ref=grid.read_tsv(grid.ROOT/"meaning/first-choice.tsv")
    out=[]
    for tag,v,group,spell in across.texts(Path(sys.argv[2])):
        if v=="Split" and tag in ("RF","IT"):
            continue
        for i in (0,1):
            score=across.learn(group[i])
            direction=(["First to last","Last to first"] if spell is tuple else ["2 to 3","3 to 2"])[i]
            res=compare(score,group[1-i],spell)
            prior=ref[len(out)]
            assert [tag,v,direction]==[prior[k] for k in ["text","book","direction"]]
            assert sum(res[:3])==int(prior["lost"])
            out.append([tag,v,direction,int(prior["lost"]),*res])
    for r in out[:8]:
        print(*r)
    for family in ("Usual B","Another usual B","German prose","German verse"):
        part=[r for r in out if r[0]==family]
        result=[r[-1] for r in part if r[-1]!="None"]
        print(family,[sum(v) for v in zip(*(r[3:-1] for r in part))],len(result),median(result),sum(d>0 for d in result))
    with (grid.ROOT/"meaning/first-pool.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("text book direction lost same all tied other spelling usable extra".split())
        w.writerows(out)
    print(len(out))


if __name__=="__main__":
    main()
