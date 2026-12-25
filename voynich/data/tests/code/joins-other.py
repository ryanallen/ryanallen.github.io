"""Look for shorter forms on the same page in each hand.

    python tools/joins-other.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
import random
import grid


def sample():
    rows=defaultdict(list)
    for r in grid.read_voynich():
        if r["unit"]=="P" and not r["sequence"] and r["hand"] in ("1","2","3","4","5"):
            rows[r["page"]].append(r)
    for p,lines in rows.items():
        words=[grid.words_of(r["body"],False) for r in lines]
        body=[w for l in words for w in l[1:] if w.isalpha()]
        start=[l[0] for i,l in enumerate(words) if i and l and l[0].isalpha() and words[i-1]
               and not lines[i]["start"] and not lines[i-1]["end"]]
        yield lines[0]["section"],lines[0]["hand"],body,start


def count(body,starts):
    inside=Counter(len(w) for w in body if w.startswith("k"))
    items=[w for w in starts if w.startswith("k") and len(w)>1]
    use=[w for w in items if inside[len(w)]]
    return len(items),len(use),sum(w[1:] in body for w in use),sum(w[1:] in body for w in items)


def main():
    totals=defaultdict(Counter)
    rng=random.Random(248)
    for section,h,body,starts in sample():
        extra=[w for w in body if not w.startswith("k")]
        fixed=["k"+rng.choice(extra) for _ in starts] if extra else []
        for key,words in [(("Plants" if section=="H" else "Other",h),starts),
                          (("Made up, k before a word on the page",h),fixed)]:
            totals[key].update(dict(enumerate(count(body,words))))
    rows=[[name,h,*[v[j] for j in range(4)]] for (name,h),v in sorted(totals.items())]
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/joins-other.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("section hand starts options found all".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
