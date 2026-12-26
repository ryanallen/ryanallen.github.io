"""Match chapter lengths across the three cuts of the follower test."""
from collections import Counter
import csv
import importlib
import grid
import formula

recipe = importlib.import_module("recipe-word-after")
prior = recipe.prior
settings = importlib.import_module("plant-letter-settings")


def cases():
    real = settings.copies()
    names = real["ZL"][1]
    full = Counter(names[p] for p in real["ZL"][0])
    eligible = [p for p in real["ZL"][0] if min(len(d[p]) for d,_ in real.values())>=50]
    valid = Counter(names[p] for p in eligible)
    ids = [p for s in sorted(full) if full[s]==valid[s]==4 for p in eligible if names[p]==s][:60]
    n = len(ids)
    assert n==52
    for path in sorted((grid.ROOT/"sources/corpora/corema").rglob("*.xml")):
        entries = [ws for ws,_ in recipe.recipes.recipes(path,True) if len(ws)>=50]
        if len(entries)>=n:
            yield "Recipe",path.stem,0,entries[:n]
    yield "Latin","Prose",0,[ws for _,ws in prior.headings.text() if len(ws)>=50][:n]
    verse = [[w for line in e["lines"] for w in line] for e in formula.macer_entries()]
    yield "Latin","Verse",0,[ws for ws in verse if len(ws)>=50][:n]
    for src,seed,pages,_ in prior.apart.cases(range(835000,836200,100)):
        yield "Fake" if seed else "Book",src,seed,[pages[p] for p in ids]


def rows():
    for kind,src,seed,book in cases():
        assert len(book)==52 and min(map(len,book))>=50
        overlap = sum(max(0,80-len(ws)) for ws in book)
        for label,sl in [("First",slice(40)),("After",slice(10,50)),("Last",slice(-40,None))]:
            tests = list(prior.measure([ws[sl] for ws in book]))
            yield [kind,src,seed,label,overlap,len(tests),*max(tests,key=lambda r:r[7])]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/recipe-word-cuts.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("kind source trial part overlap choices word pages groups next uses right common gain same any".split())
        wr.writerows(data)
    for k in ("Book","Fake","Recipe","Latin"):
        for part in ("First","After","Last"):
            sub = [r for r in data if r[0]==k and r[3]==part]
            print(k,part,len(sub),sum(r[-1]<=24 for r in sub),sum(r[-3]<=2 for r in sub),
                  min(r[4] for r in sub),max(r[4] for r in sub),sorted(r[-3] for r in sub))
