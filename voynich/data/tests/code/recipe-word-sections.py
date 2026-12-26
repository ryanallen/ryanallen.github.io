"""Compare eight first uses across pages of the same section."""
import collections
import csv
import importlib
import numpy as np
import texts_all
import grid

eight = importlib.import_module("recipe-word-eight")


def samples():
    for src,num,entries in eight.languages.prior.cases():
        if src in ("ZL","IT","RF") or num:
            yield "Plants",src,num,"First",entries
    ids = {r["page"]:r["sheet"] for r in texts_all.R}
    baths = [p for p,s in ids.items() if s.startswith("M")]
    stars = [p for p,s in ids.items() if s.startswith("T")]
    assert len(baths)==16 and len(stars)==15
    for src in ("ZL","IT","RF"):
        pages = collections.defaultdict(list)
        for r in texts_all.copy(src):
            pages[r["page"]].extend(r["w"])
        for kind,ps in (("Bath A",baths[:15]),("Bath B",baths[-15:]),("Stars",stars)):
            for part in ("First","Last"):
                blocks = []
                for p in ps:
                    ws = pages[p][:160] if part=="First" else pages[p][-160:]
                    blocks.extend(ws[k:k+40] for k in range(0,160,40))
                yield kind,src,0,part,blocks


def rows():
    for kind,src,num,part,entries in samples():
        rng = np.random.default_rng(841)
        for order,x in (("Book",entries),("Mixed",[list(rng.permutation(ws)) for ws in entries])):
            yield [kind,src,num,part,order,*eight.test(x)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/recipe-word-sections.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("kind source run part order types choices pairs matches expected extra mixes".split())
        wr.writerows(data)
    for r in data:
        if r[2]==0 and r[4]=="Book":
            print(*r)
    print("mixed",sum(r[4]=="Mixed" and r[-1]<=24 for r in data))
