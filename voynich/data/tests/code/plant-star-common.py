"""Hold line addresses fixed and isolate positions with matching transcriptions."""
import csv
import importlib
import re
from functools import lru_cache
from statistics import mean
import grid
import texts_all

compare = importlib.import_module("plant-star-readings")
baths = compare.baths
copies = ("ZL","IT","RF")


def aligned(a,b,c):
    @lru_cache(None)
    def choose(i,j,k):
        if i==len(a) or j==len(b) or k==len(c):
            return ()
        if a[i].isalpha() and a[i]==b[j]==c[k]:
            return ((i,j,k),)+choose(i+1,j+1,k+1)
        return min((choose(i+1,j,k),choose(i,j+1,k),choose(i,j,k+1)),key=lambda t:(-len(t),t))
    return choose(0,0,0)


def read():
    _,_,_,groups = next(baths.samples())
    ids = {p for ps in groups.values() for p in ps}
    assert ids<=texts_all.WORKING_PAGES
    data = {"ZL":{r["locus"]:r["w"] for r in texts_all.R if r["page"] in ids}}
    for name,file in (("IT","IT2a-n.txt"),("RF","RF1b-e.txt")):
        lines = {}
        for raw in texts_all.working_lines(grid.ROOT/"sources/voynich-nu/data"/file,ids):
            q = re.match(r"<([^,>]+),([^>]*)>\s*(.*)",raw)
            if q and "P" in q[2][:3]:
                ws = [w for w in grid.words_of(grid.clean(q[3]),False) if w]
                if ws:
                    assert q[1] not in lines
                    lines[q[1]] = ws
        data[name] = lines
    result = {s:[] for s in groups}
    for s,ps in groups.items():
        for p in ps:
            lengths = [0,0,0]
            for key in data["ZL"]:
                if key.split(".")[0]!=p or not all(key in lines for lines in data.values()):
                    continue
                seq = [data[src][key] for src in copies]
                lengths = [n+len(ws) for n,ws in zip(lengths,seq)]
                if max(lengths)>(190 if s.startswith("M") else 320):
                    break
                result[s].append((key,seq))
    return result


def selected(groups):
    for mode in ("Lines","Clean","Words"):
        records = {src:{s:[] for s in groups} for src in copies}
        for s,rows in groups.items():
            for key,seq in rows:
                if mode=="Clean" and not all(w.isalpha() for ws in seq for w in ws):
                    continue
                matches = aligned(*seq) if mode=="Words" else ()
                for i,src in enumerate(copies):
                    ws = seq[i]
                    if mode=="Words":
                        keep = {p[i] for p in matches}
                        ws = [w if j in keep else "-" for j,w in enumerate(ws)]
                    records[src][s].append(ws)
        for src in copies:
            yield mode,src,records[src]


def measure(parts):
    sources = [v for s,v in parts.items() if s.startswith("M")]
    stars = {s:v for s,v in parts.items() if s.startswith("T")}
    words = sum(w.isalpha() for part in sources for ws in part for w in ws)
    vals = {}
    for s,lines in stars.items():
        total = list(map(sum,zip(*(baths.counts(source,lines) for source in sources))))
        vals[s] = [sum(map(len,sources)),words,len(lines),sum(w.isalpha() for ws in lines for w in ws),
                   total[2],total[3],round(100*total[3]/total[2],5)]
    for s,row in vals.items():
        yield [s,*row,round(mean(v[-1] for k,v in vals.items() if k!=s)-row[-1],5)]


if __name__=="__main__":
    data = [[mode,src,*r] for mode,src,parts in selected(read()) for r in measure(parts)]
    with (grid.ROOT/"meaning/plant-star-common.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("mode source sheet bath words lines kept eligible possible rate gap".split())
        wr.writerows(data)
    for r in data:
        if r[2]=="T2":
            print(*r)
