"""Check private doubled words in the same lines in three readings."""
from collections import Counter,defaultdict
import csv
import importlib
import random
import re
import grid
import texts_all

first = importlib.import_module("recipe-word-first")


def readings():
    ids = {p for src,n,pages in first.trial.samples([]) for p in pages}
    assert len(ids)==14 and ids<=texts_all.WORKING_PAGES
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
    for src,n,pages in first.trial.samples([]):
        for p in pages:
            assert [v for k,v in data[src].items() if k.startswith(p+".")]==pages[p]
    return data


def eligible(lines):
    pages = defaultdict(Counter)
    for key,ws in lines.items():
        pages[key.split(".")[0]].update(ws)
    freq = sum(pages.values(),Counter())
    starts = {}
    seen = defaultdict(set)
    for key,ws in lines.items():
        p = key.split(".")[0]
        for w in ws:
            if w not in seen[p] and freq[w]==pages[p][w]>=2:
                starts[w] = key
            seen[p].add(w)
    return starts


def rows():
    data = readings()
    common = {k for k,ws in data["ZL"].items() if all(w.isalpha() for w in ws)
              and all(lines.get(k)==ws for lines in data.values())}
    starts = {src:eligible(lines) for src,lines in data.items()}
    shared = {w:k for w,k in starts["ZL"].items() if k in common and all(s.get(w)==k for s in starts.values())}
    for src,lines in [*data.items(),("Agree",{k:v for k,v in data["ZL"].items() if k in common})]:
        valid = shared if src=="Agree" else starts[src]
        cases = [(w,k,lines[k]) for w,k in valid.items() if lines[k].count(w)>=2]
        rng = random.Random(848)
        if not cases:
            yield [src,len(lines),len(valid),0,"-","-",0,0,0,0]
        for w,k,ws in cases:
            def hit(row):
                i = row.index(w)
                return int(i+1<len(row) and row[i+1]==w)
            draws = sum(hit(first.mix({"page":[ws]},rng)["page"][0]) for _ in range(999))
            yield [src,len(lines),len(valid),len(cases),w,k,ws.index(w)+1,ws.count(w),hit(ws),draws]
    for src in data:
        result = [(r["page"],r["w"].count("qotcheo")) for r in texts_all.copy(src) if "qotcheo" in r["w"]]
        print(src,result)


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/recipe-word-alone.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source lines eligible chances word line place uses hit mixes".split())
        wr.writerows(data)
    for src in ("ZL","IT","RF","Agree"):
        sub = [r for r in data if r[0]==src]
        print(sub[0][:4] if sub else src, sum(r[-1] for r in sub)/999)
        for r in sub:
            if r[-2]:
                print(*r)
