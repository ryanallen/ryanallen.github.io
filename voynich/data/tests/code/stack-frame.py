"""Compare fitted left edges with the independent word archive in its own units.

    python tools/stack-frame.py sources/corpora
"""
from collections import defaultdict
import csv
import difflib
import importlib
import json
from statistics import median

w = importlib.import_module("stack-width")
grid = w.grid
base = grid.ROOT/"sources/rozanova-temerev/voynich-units/data/voynich-units/morphometry_voynichese/voynichese_boxes"


def align(page, rows, fitted):
    words, boxes = json.loads((base/f"{page}.js").read_text(encoding="utf8"))
    theirs = [words[b[0]][0] for b in boxes]
    ours = [(r["locus"],j,word) for r in rows for j,word in enumerate(grid.words_of(r["body"],False),1)]
    match = difflib.SequenceMatcher(None,[r[2] for r in ours],theirs,autojunk=False)
    table = {}
    sizes = []
    for a,b,n in match.get_matching_blocks():
        for i in range(n):
            loc,j,word = ours[a+i]
            got = fitted.get((loc,j))
            if not got or got[0]!=word:
                continue
            _,x,y,width,height = boxes[b+i]
            size = len(w.b.edge.signs({"body":word}))
            if size:
                sizes.append(width/size)
                if j==1:
                    table[loc] = (x,y,got[1],n)
    return table,median(sizes)


def main():
    with (grid.ROOT/"meaning/stack-margin.tsv").open(encoding="utf8") as f:
        chosen = {r["page"]:(r["top"],r["bottom"]) for r in csv.DictReader(f,delimiter="\t")}
    coord = w.b.boxes(chosen)
    pages = defaultdict(list)
    for row in grid.read_voynich():
        if row["page"] in chosen and row["unit"]=="P":
            pages[row["page"]].append(row)
    data = []
    for page,(top,bottom) in chosen.items():
        rows = pages[page]
        table,width = align(page,rows,coord[page])
        first = table[top]
        second = table[bottom]
        assert first[1] < second[1]
        loc = [r["locus"] for r in rows if not r["sequence"] and w.b.edge.signs(r)]
        i = loc.index(top)
        assert loc[i+1]==bottom
        near = [(table[a],table[b]) for j,(a,b) in enumerate(zip(loc,loc[1:]))
                if 0<abs(j-i)<=5 and a in table and b in table and table[a][1]<table[b][1]]
        data.append([page,top,bottom,first[0],second[0],f"{width:.2f}",f"{abs(first[0]-second[0])/width:.3f}",
                     first[2],second[2],min(first[3],second[3]),len(near),
                     sum(a[0]==b[0] for a,b in near),sum(a[2]==b[2] for a,b in near)])
        print(*data[-1])
    with (grid.ROOT/"meaning/stack-frame.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("page top bottom upper lower width gap fitted1 fitted2 length near raw same".split())
        writer.writerows(data)


if __name__=="__main__":
    main()
