"""Test the same generated books with all adjacent lines kept together.

    python tools/maker-all-lines.py sources/corpora SCRATCH

Run maker-pair.py first.
"""
from collections import defaultdict
import csv
import importlib
import json
from pathlib import Path
import statistics as st
import sys

maker = importlib.import_module("maker-lines")
grid = maker.grid


def read(path,keys):
    pages = defaultdict(list)
    sizes = []
    with path.open(encoding="utf8") as f:
        for text in f:
            page = text[1:].partition(".")[0]
            if page in keys:
                line, = grid.read_page(page,text,{})
                words = grid.words_of(line["body"],False)
                sizes.append((line["locus"],len(words)))
                pages[page].append((maker.edge.signs(line),words))
    assert set(pages)==keys
    source = json.loads(Path(str(path)+".json").read_text(encoding="utf8"))["sizes"]
    assert sizes==[(k.partition(",")[0],n) for k,n in source if k.partition(".")[0] in keys]
    return pages,sizes


def matches(pages):
    hits = near = 0
    for lines in pages.values():
        for (_,a),(_,b) in zip(lines,lines[1:]):
            for i,u in enumerate(a):
                for j in range(max(i-1,0),min(i+2,len(b))):
                    hits += int(i==j and u==b[j])
                    near += int(u==b[j])
    return hits,near


def main():
    folder = Path(sys.argv[2]).resolve()
    use,_ = maker.working()
    keys = {k for k in use if use[k]=="B"}
    with (grid.ROOT/"meaning/maker-pair.tsv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f,delimiter="\t"))
    out = []
    sizes = None
    for n,r in enumerate(rows):
        path = folder/f"pair-{r['seed']}-{n%4}.txt"
        pages,layout = read(path,keys)
        if sizes is None:
            sizes = layout
        assert sizes==layout
        vals = maker.measure("","B",[[signs for signs,_ in lines] for lines in pages.values()])
        out.append([r["seed"],r["version"],r["close"],vals[3],vals[4],vals[5],vals[9],*matches(pages)])
    assert len(out)==96
    print("B lines",len(sizes),"adjacent pairs",out[0][3])
    for j in range(4):
        print(out[j][1])
        for i in (6,7,8):
            vals = [float(r[i]) for r in out[j::4]]
            diffs = [a-float(b[i]) for a,b in zip(vals,out[::4])]
            print(i,round(st.mean(vals),4),sum(d>0 for d in diffs),sum(d==0 for d in diffs),round(st.stdev(diffs),4))
    with (grid.ROOT/"meaning/maker-all-lines.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("seed version close pairs repeats hit percent same near".split())
        writer.writerows(out)


if __name__=="__main__":
    main()
