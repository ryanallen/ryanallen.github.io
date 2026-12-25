"""Choose a spread cutoff on nonsense before checking measured word boxes.

    python tools/room-steady.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import random
import statistics as st

edge = importlib.import_module("room-edge")
boxes = importlib.import_module("stack-boxes")
grid = boxes.grid
SIZE = 12


def made(seed):
    rng = random.Random(seed)
    data = {}
    for change in (0,2,5):
        values = []
        for j in range(800):
            caps,rows = edge.make(rng,change)
            widths = [sum(map(sum,row))/10+len(row)-1 for row in rows[:SIZE]]
            values.append(st.stdev([round(x*3)/3 for x in widths]))
        data[change] = values
    return data


def choose(train):
    # Retain as many straight pages as possible while accepting at most
    # one in twenty with the most uneven edge.
    candidates = [i/20 for i in range(10,81)]
    return max(t for t in candidates if sum(v<=t for v in train[5])<=len(train[5])*.05)


def observed():
    use = {r["page"]:r for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development" and r["currier"] in ("A","B")}
    coord = boxes.boxes(use)
    for key,meta in sorted(use.items()):
        widths,ends = [],[]
        for line in (grid.TEXT/(key+".txt")).read_text(encoding="utf8").splitlines():
            if "<->" in line:
                continue
            for r in grid.read_page(key,line,meta):
                if r["unit"]!="P" or r["sequence"] or r["end"]:
                    continue
                words = grid.words_of(r["body"],False)
                if len(words)<3:
                    continue
                last = coord[key].get((r["locus"],len(words)))
                if not last or last[0]!=words[-1]:
                    continue
                for j,word in enumerate(words[1:-1],2):
                    b = coord[key].get((r["locus"],j))
                    if b and b[0]==word:
                        n = len(boxes.edge.signs({"body":word}))
                        if n:
                            widths.append((b[2]-b[1])/n)
                ends.append(last[2])
                if len(ends)==SIZE:
                    break
            if len(ends)==SIZE:
                break
        if len(ends)==SIZE and widths:
            yield key,meta["currier"],st.stdev(ends)/st.median(widths)


def main():
    train = made(205)
    cutoff = choose(train)
    out = []
    for phase,series in (("Pick the rule",train),("Try it again",made(1205))):
        for change,values in series.items():
            out.append([phase,str(change),"Made up",len(values),f"{cutoff:.2f}",
                        f"{st.median(values):.3f}",sum(v<=cutoff for v in values)])
            print(*out[-1],flush=True)
    counts = defaultdict(list)
    for key,style,spread in observed():
        counts[style].append(spread)
        out.append(["Voynich","Unknown",key,1,f"{cutoff:.2f}",f"{spread:.3f}",int(spread<=cutoff)])
    for style,v in counts.items():
        print(style,len(v),sum(x<=cutoff for x in v),st.median(v))
    with (grid.ROOT/"meaning/room-steady.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("phase change page number cutoff spread passed".split())
        writer.writerows(out)


if __name__=="__main__":
    main()
