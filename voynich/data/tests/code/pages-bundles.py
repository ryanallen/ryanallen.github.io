"""What remains if I give up matching by distance but keep the hand and style?

    python tools/pages-bundles.py sources/corpora
"""
from collections import Counter, defaultdict
from itertools import combinations
import csv
import random
import grid


def audit(lines,limit,randomize):
    size,meta = Counter(),{}
    for line in lines:
        if line["unit"]!="P" or line["sequence"] or not line["hand"].isdigit():
            continue
        p = line["page"]
        size[p] += sum(w.isalpha() for w in grid.words_of(line["body"],False))
        meta[p] = line["sheet"],line["hand"],line["currier"],line["section"]
    pages = sorted(p for p in meta if size[p]>=limit)
    kinds = [meta[p][3] for p in pages]
    if randomize:
        random.Random(218).shuffle(kinds)
    bundles = defaultdict(lambda:defaultdict(set))
    sheets = defaultdict(set)
    for p,kind in zip(pages,kinds):
        sheet,h,s,_ = meta[p]
        bundles[sheet[0],h,s][kind].add(sheet)
        sheets[sheet,h,s].add(kind)
    mixed = {b:k for b,k in bundles.items() if len(k)>1}
    ready = sum(any(len(xs)>1 and any(y not in pair for other,ys in choices.items() if other!=kind
                                 for y in ys for pair in combinations(sorted(xs),2))
                    for kind,xs in choices.items()) for choices in mixed.values())
    if not randomize:
        print(limit,len(set(meta[p][0] for p in pages)),dict(mixed))
    return [limit,"Random" if randomize else "Manuscript",len(pages),len(sheets),
            sum(len(v)>1 for v in sheets.values()),len(bundles),len(mixed),ready]


def main():
    lines = grid.read_voynich()
    rows = [audit(lines,n,shuffle) for n in (1,20,50) for shuffle in (False,True)]
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/pages-bundles.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("limit type pages sheets mixed bundles both usable".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
