"""Check each of sixteen spellings beyond the stretches of three clear words."""
import csv
import importlib

import grid

base = importlib.import_module("star-set-aside")


def rows():
    sheets,_ = base.setup()
    t,w,_ = base.sites.other.around.warm.long.layout()
    gaps = base.sites.other.around.check.marks(t,w)
    names = {l:p[0] for p,ls in zip(t["pages"],t["lines"],strict=True) if p[0] in sheets
             for n,_,_,_,l in ls if (p[0],l) not in gaps}
    readings = list(base.sites.readings.copies(set(names)))
    items = [r for r in grid.read_tsv(grid.ROOT/"meaning/star-names.tsv") if r["kind"]=="Book"]
    assert len(items)==16 and len(readings)==6
    print(len(names))
    for r in items:
        word = r["word"]
        first = r["first"].split()
        other = set()
        present = []
        for key,space,lines in readings:
            matches = {l for l,a in lines.items() if word in a}
            outside = {l for l in matches if sheets[names[l]]!="T2"}
            other.update(outside)
            present.append(matches)
        stable = set(first).intersection(*present)
        pages = {names[l] for l in stable}
        valid = len(pages)>=2 and (r["both"]=="0" or "f115v" in pages) and not other
        print(word,r["good"],int(valid),sorted(other))
        for l in first:
            for (key,space,lines),hits in zip(readings,present):
                a = lines.get(l,[])
                if l not in hits:
                    print("  ",l,key,space," ".join(a))
                yield [word,l,key,space,int(l in hits),int(l in stable),r["good"],int(valid),
                       " ".join(sorted(other)) or "-"," ".join(a) or "-"]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-full-lines.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("word line source spaces here agree before after other reading".split())
        wr.writerows(data)
    print(len(data))
