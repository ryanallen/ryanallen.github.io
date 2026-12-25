"""Do more words on a line go with shorter words?

    python tools/maker-room.py sources/corpora SCRATCH

Use the ordinary settings of the separate writers from maker-pair.py.
"""
from collections import defaultdict
import csv
import importlib
from pathlib import Path
import sys
import numpy as np

maker = importlib.import_module("maker-lines")
grid = maker.grid
stack = maker.edge.stack


def parse(raw, use):
    result = defaultdict(dict)
    for line in raw:
        page = line[1:].partition(".")[0]
        if page in use:
            for r in grid.read_page(page,line,{}):
                if r["unit"]=="P":
                    sizes = [len(maker.edge.signs({"body":w})) for w in grid.words_of(r["body"],False)]
                    if sizes:
                        result[page][r["locus"]] = (sizes, not r["end"] and "<->" not in line)
    return result


def source():
    use,_ = maker.working()
    meta = {r["page"]:r for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    assert set(use)<=set(meta)
    real = parse((s for k in sorted(use) for s in
                  (grid.TEXT/(k+".txt")).read_text(encoding="utf8").splitlines()),use)
    groups = {"Plant pages in A":[],"Other pages":[]}
    for key in sorted(use):
        r = meta[key]
        plant = (r["section"],r["currier"],r["hand"])==("H","A","1")
        groups["Plant pages in A" if plant else "Other pages"].append(key)
    return real,groups


def score(pages,seed,tries=100):
    rng = np.random.default_rng(seed)
    sizes,means = [],[]
    for page in pages:
        if len(page)<2:
            continue
        n = np.array(list(map(len,page)))
        words = np.concatenate(page)
        mixes = np.tile(words,(tries+1,1))
        mixes[1:] = rng.permuted(mixes[1:],axis=1)
        avg = np.add.reduceat(mixes,np.cumsum(n)-n,axis=1)/n
        sizes.append(n)
        means.append(avg)
    def correlations(x,y):
        x = x-x.mean()
        y = y-y.mean(axis=1,keepdims=True)
        return (y*x).sum(axis=1)/np.sqrt((x*x).sum()*(y*y).sum(axis=1))
    allx = np.concatenate(sizes)
    ally = np.concatenate(means,axis=1)
    within = correlations(np.concatenate([x-x.mean() for x in sizes]),
                          np.concatenate([y-y.mean(axis=1,keepdims=True) for y in means],axis=1))
    out = [correlations(allx,ally)[0],within[0],within[1:].mean()]
    assert np.isfinite(out).all()
    return [len(sizes),len(allx),*[f"{x:.5f}" for x in out],int(sum(within[1:]<=within[0]))]


def main():
    folder = Path(sys.argv[2]).resolve()
    real,groups = source()
    books = {"Voynich":real}
    for i in range(18800,18824):
        with (folder/f"pair-{i}-0.txt").open(encoding="utf8") as f:
            books[f"Fake {i}"] = parse(f,real)
    data = []
    for label,keys in groups.items():
        for middle in (False,True):
            layout = {k:[l for l,(v,keep) in real[k].items() if (keep or not middle)
                         and all(l in g[k] for g in books.values())] for k in keys}
            block = []
            for name,g in books.items():
                pages = [[g[k][l][0] for l in layout[k]] for k in keys]
                block.append([label,name,"Inside paragraphs" if middle else "All lines",*score(pages,194)])
            print(block[0],np.mean([list(map(float,r[5:8])) for r in block[1:]],axis=0))
            data.extend(block)
    german = []
    for path in sorted((grid.ROOT/"sources/corpora/rem").glob("*.xml")):
        name,pages = stack.german(path,True)
        if len(pages)<10:
            continue
        words = [[list(map(len,row)) for row in page if row] for page in pages]
        german.append(["German",name,"All lines",*score(words,194)])
    print("German median",np.median([list(map(float,r[5:8])) for r in german],axis=0))
    with (grid.ROOT/"meaning/maker-room.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("group book scope pages lines overall within shuffled lower".split())
        writer.writerows(data+german)


if __name__=="__main__":
    main()
