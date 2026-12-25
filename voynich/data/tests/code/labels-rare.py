"""Count only labels found in the paragraphs of one page from a matched set.

    python tools/labels-rare.py sources/corpora
"""
from collections import Counter
import csv
import importlib
import random

plant = importlib.import_module("labels-plant")
near = plant.near


def rare(groups,body):
    out = {}
    for pages in groups.values():
        freq = Counter(w for p in pages for w in set(body[p]))
        for p in pages:
            out[p] = {w for w in body[p] if freq[w]==1}
    return out


def main():
    rng = random.Random(212)
    groups,text,labels = near.sample()
    pages = [p for group in groups.values() for p in group]
    once = rare(groups,text)
    matches = Counter(w for p in pages for w in labels[p] & set(text[p]))
    allpages = Counter(w for p in text for w in set(text[p]))
    print("hits",sum(matches.values()),"different",len(matches))
    for pageset in groups.values():
        counts = Counter(x for p in pageset for x in set(text[p]))
        for p in pageset:
            for w in sorted(labels[p] & set(text[p])):
                print(p,w,counts[w],allpages[w])
    _,_,_,observed,other,hist = list(near.score(groups,once,labels))[-1]
    above = sum(v for k,v in hist.items() if k>=observed)/sum(hist.values())
    print("one page", observed,other,above)
    out = {n:[0,0,0] for n in plant.SIZES}
    for trial in range(plant.TRIALS):
        body,piles = near.pretend(groups,text,labels,0,rng)
        order = rng.sample(pages,len(pages))
        last = 0
        for n in plant.SIZES:
            for p in order[last:n]:
                plant.plant(rng,body[p],piles[p])
            last = n
            _,_,_,hits,_,h = list(near.score(groups,rare(groups,body),piles))[-1]
            tied = sum(v for k,v in h.items() if k>=hits)
            out[n][0] += hits
            out[n][1] += hits<=observed
            out[n][2] += 20*tied<=sum(h.values())
    with (near.grid.ROOT/"meaning/labels-plant.tsv").open(encoding="utf8") as f:
        original = {int(r["pages"]):r for r in csv.DictReader(f,delimiter="\t")}
    rows = []
    for n,(total,low,found) in out.items():
        assert int(original[n]["trials"])==plant.TRIALS
        rows.append([n,plant.TRIALS,f"{total/plant.TRIALS:.3f}",low,found,original[n]["flags"]])
    print(*rows,sep="\n")
    with (near.grid.ROOT/"meaning/labels-rare.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("pages trials average low found earlier".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
