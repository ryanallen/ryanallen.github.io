"""Separate line selection, omitted notation and spacing at the current opening.

    python tools/star-copies.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

readers=importlib.import_module("labels-readers")
N=5000


def flags(w):
    return [w.endswith("dy"),"ed" in w,"al" in w]


def copies():
    pages={"f108v","f111r"}
    for name,file in [("ZL",None),("IT","IT2a-n.txt"),("RF","RF1b-e.txt")]:
        data=grid.read_voynich() if not file else readers.read(file,pages)
        lookup={r["locus"]:r["body"] for r in data if r["page"] in pages and r["unit"]=="P" and not r["sequence"]}
        yield name,lookup


def rows():
    rng=np.random.default_rng(496)
    copies_by_name=dict(copies())
    for p,ns in [("f108v",range(48,54)),("f111r",range(1,6))]:
        for name,lookup in copies_by_name.items():
            for j in ns:
                key=f"{p}.{j}"
                zl=grid.words_of(copies_by_name["ZL"][key],False)
                words=grid.words_of(lookup[key],False)
                tag="Same" if words==zl else "Spaces" if "".join(zl)=="".join(words) else "Letters or marks"
                used=[w for w in words if w.isalpha()]
                skip=[w for w in words if not w.isalpha()]
                yield [name,key,tag,len(words),len(skip),*np.sum([flags(w) for w in used],axis=0),
                       " ".join(skip) or "-"," ".join(words),"-","-"]
            for opened in (False,True):
                all_words=[w for j in ns for w in grid.words_of(lookup[f"{p}.{j}"],opened)]
                clean=[w for w in all_words if w.isalpha()]
                select=slice(-50,None) if p=="f108v" else slice(50)
                assert len(clean)>=50
                for rule,subset in [("Slide",clean[select]),("Hold",all_words[select]),("Whole",all_words)]:
                    used=[w for w in subset if w.isalpha()]
                    ngone=len(subset)-len(used)
                    score=np.sum([flags(w) for w in used],axis=0)
                    gap=["-","-"]
                    if rule=="Whole" and ngone:
                        base=[w for j in ns for w in grid.words_of(copies_by_name["ZL"][f"{p}.{j}"],opened)]
                        assert all(w.isalpha() for w in base)
                        mask=rng.permuted(np.tile(np.arange(len(base)),(N,1)),axis=1)[:,:ngone]
                        ed=np.array(["ed" in w for w in base])
                        remaining=ed.sum()-ed[mask].sum(axis=1)
                        gap=[N,sum(remaining<=score[1])]
                    yield [name,p,rule+(" open" if opened else " shut"),len(subset),ngone,*score,"-","-",*gap]

def main():
    with (grid.ROOT/"meaning/star-copies.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy place rule words skip dy ed al removed line tries lower".split())
        for row in rows():
            w.writerow(row)
            if "shut" in row[2] or "open" in row[2] or row[2]=="Spaces":
                print(*row[:8],*row[-2:])


if __name__=="__main__":
    main()
