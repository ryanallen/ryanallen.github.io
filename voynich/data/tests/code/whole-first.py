"""Check the first-word rule in the maker's recorded pages.

    python tools/whole-first.py sources/corpora SCRATCH
"""
import importlib
import sys
import csv
import json
from collections import Counter,defaultdict
from pathlib import Path
rare=importlib.import_module("whole-rare")
grid=rare.grid


def main():
    folder=Path(sys.argv[2]).resolve()
    records=grid.read_tsv(grid.ROOT/"meaning/whole-books.tsv")
    scores=defaultdict(Counter)
    for j,r in enumerate(records):
        name="Ordinary" if j%4 in (0,3) else r["writer"]
        file=folder/f"overlap-{r['seed']}-{j%4}.txt.json"
        freq=defaultdict(Counter)
        data=json.loads(file.read_text(encoding="utf8"))["organ"]
        events=[(p,*e) for p,raw in data for e in rare.events(p,raw,freq[p])]
        assert len(events)==int(r["matches"]) and sum(t[-1] for t in events)==int(r["first"])
        total=Counter()
        for f in freq.values():
            total.update(f)
        for p,word,hit,_,first in events:
            g=rare.band(total[word]-freq[p][word])
            scores[name,g].update({"pairs":1,"start":int(first),"copy":int(hit),
                                   "startcopy":int(first and hit)})
    rows=[]
    for name in ["Ordinary","Favor the line above","No single word copies"]:
        for g in rare.groups:
            c=scores[name,g]
            rows.append([name,g,c["pairs"],c["start"],c["startcopy"],c["pairs"]-c["start"],c["copy"]-c["startcopy"]])
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/whole-first.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("writer times pairs start startcopy rest copies".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
