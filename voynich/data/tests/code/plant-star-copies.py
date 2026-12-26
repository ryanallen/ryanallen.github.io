"""Check paired neighbors in three transcriptions at matching line addresses."""
from collections import Counter,defaultdict
import csv
import importlib
import re
import grid
import texts_all

cross = importlib.import_module("plant-star-next")


def readings():
    t,_,_ = cross.warm.long.layout()
    groups = cross.ids(t)
    ids = set(sum(groups,[]))
    data = {"ZL":{r["locus"]:r["w"] for r in texts_all.R if r["page"] in ids}}
    for name,file in (("IT","IT2a-n.txt"),("RF","RF1b-e.txt")):
        lines = {}
        for t in texts_all.working_lines(grid.ROOT/"sources/voynich-nu/data"/file,ids):
            q = re.match(r"<([^,>]+),([^>]*)>\s*(.*)",t)
            if q and "P" in q[2][:3]:
                ws = [w for w in grid.words_of(grid.clean(q[3]),False) if w]
                if ws:
                    assert q[1] not in lines
                    lines[q[1]] = ws
        data[name] = lines
    for src,parts in cross.readings():
        for ps,part in zip(groups,parts):
            assert [ws for p in ps for k,ws in data[src].items() if k.startswith(p+".")]==part
    return data,groups


def match(ws,pair):
    if not ws:
        return "Missing"
    if pair in zip(ws,ws[1:]):
        return "Both"
    return "String" if "".join(pair) in "".join(ws) else "Other"


def rows():
    data,groups = readings()
    sites = []
    counts = []
    for ps in groups:
        pairs = defaultdict(list)
        words = Counter()
        for key,ws in data["IT"].items():
            if key.split(".")[0] not in ps:
                continue
            words.update(w for w in ws if w.isalpha())
            for a,b in sorted(set(zip(ws,ws[1:]))):
                if a.isalpha() and b.isalpha() and a!=b:
                    pairs[a,b].append(key)
        counts.append(words)
        sites.append(pairs)
    for pair in sorted(sites[0].keys() & sites[1].keys()):
        rare = int(any(max(d[w] for d in counts)<=3 for w in pair))
        for name,ps in zip(("Plants","Stars"),sites):
            for n,key in enumerate(ps[pair],1):
                yield [*pair,rare,name,n,key,*(match(data[src].get(key),pair) for src in ("ZL","RF"))]
                if rare:
                    for src in data:
                        print(key,src,*data[src].get(key,[]))


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-star-copies.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("word next rare section number line zl rf".split())
        wr.writerows(data)
    for mode in ("All","First"):
        sub = [r for r in data if mode=="All" or r[4]==1]
        seen = set(tuple(r[:2]) for r in sub)
        paired = [set(tuple(r[:2]) for r in sub if r[3]==label and r[-2:]==["Both","Both"])
                  for label in ("Plants","Stars")]
        print(mode,len(seen),len(paired[0]&paired[1]),len(sub))
        for r in sub:
            if r[2]:
                print(*r)
