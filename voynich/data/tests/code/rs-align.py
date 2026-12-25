"""Check r and s readings at positions counted from each end of a line.

    python tools/rs-align.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import random
import grid

same = importlib.import_module("rs-same")


def anchors(words):
    pairs = defaultdict(list)
    for i in range(1,len(words)-1):
        a,b = words[i-1],words[i+1]
        if a.isalpha() and b.isalpha():
            pairs[a,b].append(i)
    return {pair:ids[0] for pair,ids in pairs.items() if len(ids)==1}


def compare(lines):
    matches = [anchors(line) for line in lines]
    for pair,i in matches[0].items():
        if any(pair not in m for m in matches[1:]):
            continue
        ids = [m[pair] for m in matches]
        triple = [words[j] for words,j in zip(lines,ids)]
        if (all(w.isalpha() and len(w)>1 and w[-1] in "rs" for w in triple)
                and len({w[:-1] for w in triple})==1):
            left = len(set(ids))==1
            right = len({len(v)-j for v,j in zip(lines,ids)})==1
            yield i+1,triple,left,right


def main():
    assert anchors("aa ar bb aa as bb".split())=={("ar","aa"):2,("bb","as"):3}
    assert list(compare([line.split() for line in ("aa ar bb","aa as bb x","aa ar bb")]))==[
        (2,["ar","as","ar"],True,False)]
    keys = same.rs.readers.t.DEV
    other = [{r["locus"]:grid.words_of(r["body"],False) for r in same.rs.readers.read(f,keys)
              if r["unit"]=="P"} for f in ("IT2a-n.txt","RF1b-e.txt")]
    groups = defaultdict(list)
    for r in grid.read_voynich():
        k = r["locus"]
        if r["unit"]!="P" or r["sequence"]:
            continue
        lines = [grid.words_of(r["body"],False)]+[d.get(k,[]) for d in other]
        equal = len(set(map(len,lines)))==1
        for i,(a,b,c),left,right in compare(lines):
            tag = "Both ends" if left and right else (
                "Left only" if left else "Right only" if right else "Neither end")
            if equal and tag!="Both ends":
                tag = "Equal count, shifted"
            groups[tag].append((r["page"],a,b,c))
            if a.endswith("as") and a!=b==c:
                print(tag,k,i,a,b)
    rng = random.Random(235)
    rows = []
    for tag,data in [*sorted(groups.items()),("All",sum(groups.values(),[]))]:
        blocks = defaultdict(list)
        for page,a,b,c in data:
            blocks[page,a[-1]].append((a!=b,a!=c))
        ends = [a!=b==c for _,a,b,c in data if a.endswith("as")]
        rows.append(same.run(tag,blocks,rng)+[len(ends),sum(ends)])
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/rs-align.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("where count it rf both random high ends hits".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
