"""Check both sides of each possible join and where the whole spelling appears."""
from collections import defaultdict
import csv
import importlib
import re

import grid

join = importlib.import_module("plant-join")
around = join.around
readers = around.check.readers


def lines(pages):
    assert len(pages)==78 and pages<=readers.t.DEV
    for name,fn in [("ZL",None),("IT","IT2a-n.txt"),("RF","RF1b-e.txt")]:
        raw = (readers.t.working_lines(grid.ROOT/"sources/voynich-nu/data"/fn,pages) if fn else
               (line for p in sorted(pages) for line in (grid.TEXT/(p+".txt")).read_text(encoding="utf8").splitlines()))
        source = {}
        for line in raw:
            m = re.match(r"<([^,>]+),[@+=*&~/]P[^>]*>\s*(.*)",line)
            if not m:
                continue
            row = grid.read_page(m[1].split(".")[0],line,{})
            if not row or row[0]["sequence"]:
                continue
            assert m[1] not in source
            source[m[1]] = m[2].split("<->")
        for split in [False,True]:
            yield {l:[grid.words_of(grid.clean(part),split) for part in pair] for l,pair in source.items()}


def pair(parts,j,control):
    if not parts[j-1] or not parts[j]:
        return ()
    if not control:
        return parts[j-1][-1],parts[j][0]
    for chunk in parts[j:]:
        for a,b in zip(chunk,chunk[1:]):
            if a.isalpha() and b.isalpha():
                return a,b
    return ()


def rows():
    t,w,_ = around.tiny.context()
    sheets = {p[0]:p[1] for p in t["pages"][2:]}
    versions = list(lines(set(sheets)))
    reference = versions[0]
    seen = defaultdict(set)
    for (p,l,i),word in w.items():
        seen[word].add(l)
    stable = {l:set.intersection(*(set(sum(v.get(l,[]),[])) for v in versions)) for l in reference}
    total = hits = 0
    for l,parts in sorted(reference.items()):
        p = l.split(".")[0]
        for j in range(1,len(parts)):
            joined = pair(parts,j,False)
            if len(joined)!=2 or not all(x.isalpha() for x in joined):
                continue
            total += 1
            def witnesses(a,b):
                return sorted(x for x in seen.get(a+b,()) if sheets[x.split(".")[0]]!=sheets[p])
            if not witnesses(*joined):
                continue
            hits += 1
            for control in [False,True]:
                ab = pair(parts,j,control)
                if not ab:
                    print("no comparison",l,j)
                    continue
                a,b = ab
                same = sum(len(v.get(l,[]))==len(parts) and pair(v[l],j,control)==ab for v in versions)
                found = witnesses(a,b)
                keep = [x for x in found if a+b in stable[x]]
                yield [l,j,"Other" if control else "Break",a,b,same,len(found),len(keep),
                       keep[0] if keep else (found[0] if found else "-"),
                       "Yes" if join.signs(a)+join.signs(b)!=join.signs(a+b) else "No"]
    assert total==381 and hits==11


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-witness.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("line ordinal type left right same found kept witness merge".split())
        for row in data:
            wr.writerow(row)
            print(*row)
