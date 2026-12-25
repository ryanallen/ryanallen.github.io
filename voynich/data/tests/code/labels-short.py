"""How many close pairs survive if we leave short words out?

    python tools/labels-short.py sources/corpora
"""
import csv
from functools import lru_cache
import grid
import importlib
from itertools import permutations
from rapidfuzz.distance.Levenshtein import distance

readers=importlib.import_module("labels-readers")
starts={"f70v2":5,"f75v":50}


def compare(entries,minimum):
    def eligible(a,b):
        return int(min(len(a),len(b))>=minimum)
    def hit(a,b):
        return eligible(a,b)*int(distance(a,b)<=1)
    inside=sum(hit(a,b) for e in entries for a,b in zip(e,e[1:]))
    words=sum(entries,())
    pairs=sum(eligible(a,b) for a,b in zip(words,words[1:]))
    bridges=[[hit(a[-1],b[0]) for b in entries] for a in entries]
    actual=sum(bridges[i][i+1] for i in range(6))
    assert inside+actual==sum(hit(a,b) for a,b in zip(words,words[1:]))
    scores=[sum(bridges[a][b] for a,b in zip(order,order[1:])) for order in permutations(range(7))]
    return pairs,inside,actual,inside+actual,round(sum(scores)/5040,5),sum(k>=actual for k in scores)


def sample():
    assert set(starts)<=readers.t.WORKING_PAGES
    for name,filename in [("ZL",None),("IT","IT2a-n.txt"),("RF","RF1b-e.txt")]:
        data=readers.read(filename,set(starts)) if filename else grid.read_voynich()
        lines={}
        for r in data:
            if r["page"] in starts and not r["sequence"] and r["unit"]=="L":
                assert r["locus"] not in lines
                lines[r["locus"]]=r["body"]
        for p,start in starts.items():
            for split in [False,True]:
                entries=tuple(tuple(grid.words_of(lines.get(f"{p}.{i}",""),split)) for i in range(start,start+7))
                yield name,p,split,entries


def main():
    rows=[]
    check=lru_cache(None)(compare)
    for name,p,split,entries in sample():
        label=" / ".join(" ".join(e) or "Missing" for e in entries)
        readable=all(e and all(w.isalpha() for w in e) for e in entries)
        for minimum in [1,4]:
            result=check(entries,minimum) if readable else ["-"]*6
            rows.append([name,p,"Split" if split else "Join",label,minimum,*result])
            print(name,p,split,minimum,*result)
        if not split or not readable:
            print(label)
    with (grid.ROOT/"meaning/labels-short.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy page spaces entries minimum pairs inside bridges total expected high".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
