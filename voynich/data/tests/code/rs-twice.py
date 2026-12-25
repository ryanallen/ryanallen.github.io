"""Compare the same word again on its page, with three ways to line up the words.

    python tools/rs-twice.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import grid

room = importlib.import_module("rs-room")
places = importlib.import_module("rs-places")


def unique(words):
    result = defaultdict(list)
    for w in words:
        if len(w)>1 and w.isalpha() and w[-1] in "rs":
            result[w[:-1]].append(w)
    return {k:v[0] for k,v in result.items() if len(v)==1}


def stems():
    keys = places.rs.readers.t.DEV
    other = [{r["locus"]:unique(grid.words_of(r["body"],False)) for r in places.rs.readers.read(f,keys)
              if r["unit"]=="P"} for f in ("IT2a-n.txt","RF1b-e.txt")]
    for r in grid.read_voynich():
        k = r["locus"]
        if r["unit"]!="P" or r["sequence"]:
            continue
        for stem,a in unique(grid.words_of(r["body"],False)).items():
            if all(stem in d.get(k,{}) for d in other):
                b,c = (d[k][stem] for d in other)
                if r["page"]=="f58v" and a=="alor":
                    print(k,a,b,c)
                yield r["page"],r["hand"],k,a,a!=b,a!=c


def test(name,rows):
    rows = list(rows)
    pairs = defaultdict(list)
    for page,h,k,w,x,y in rows:
        pairs[page,w].append((x,y))
    found = [(key,v) for key,v in pairs.items() if (True,True) in v and (False,False) in v]
    print(name,found)
    return [name,len(rows),sum(x and y for p,h,k,w,x,y in rows),len(found),
            sum(v.count((True,True))*v.count((False,False)) for key,v in found),
            room.score(name,lambda p,h,k,w:(p,w),rows)[-1]]


def main():
    assert unique(["ar","as","dar","ar"])=={"da":"dar"}
    fixed = ((p,h,k,a,a!=b,a!=c) for p,k,i,h,a,b,c in places.locations())
    out = [test("Neighbors agree",room.data()),test("Same position and count",fixed),
           test("Only one possible word on the line",stems())]
    print(*out,sep="\n")
    with (grid.ROOT/"meaning/rs-twice.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("match count both groups pairs chance".split())
        w.writerows(out)


if __name__=="__main__":
    main()
