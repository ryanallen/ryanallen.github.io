"""Check the contribution to repeats of keeping words on pages and on sheets."""
import csv
from decimal import Decimal
import numpy as np

import grid


def rows():
    with (grid.ROOT / "meaning/plant-pile.tsv").open(encoding="utf8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            a,b,c,d,e,freq = [Decimal(r[k]) for k in "abcdef"]
            pa,pb = a-c,b-d
            sa,sb = c-e,d-freq
            assert pa+sa == a-e and pb+sb == b-freq
            yield [r["rule"],r["seed"],pa,pb,(pa+pb)/2,sa,sb,(sa+sb)/2,(a+b-e-freq)/2]


if __name__ == "__main__":
    data = list(rows())
    assert len(data)==81
    with (grid.ROOT / "meaning/plant-level.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("rule seed first last page early late sheet all".split())
        wr.writerows(data)
    book = np.array(data[0][2:],dtype=float)
    print(book)
    for rule in ("Shared","Fresh"):
        a = np.array([r[2:] for r in data if r[0]==rule],dtype=float)
        above = a>book
        print(rule,np.median(a,axis=0),a.min(0),a.max(0),above.sum(0),
              [(above[:,i]&above[:,i+1]).sum() for i in [0,3]],sep="\n")
