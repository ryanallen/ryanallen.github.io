"""Test the same next-word rule in every long enough CoReMA file."""
import importlib
from collections import defaultdict
import csv
import grid

prior = importlib.import_module("plant-word-after")
recipes = importlib.import_module("recipe-wide")


def rows():
    for path in sorted((grid.ROOT/"sources/corpora/corema").rglob("*.xml")):
        eligible = [(w[:40],n) for w,n in recipes.recipes(path,True) if len(w)>=40]
        if len(eligible)<60:
            continue
        entries = [w for w,_ in eligible[:60]]
        tests = list(prior.measure(entries))
        assert tests
        yield ["Recipe",path.stem,0,len(eligible),sum(m>0 for _,m in eligible[:60]),len(tests),
               *max(tests,key=lambda r:r[7])]
    cases = defaultdict(list)
    with (grid.ROOT/"meaning/plant-word-after.tsv").open(encoding="utf8") as f:
        for r in csv.DictReader(f,delimiter="\t"):
            if int(r["trial"]) or r["source"] in ("ZL","IT","RF"):
                cases[r["source"],int(r["trial"])].append([r["word"],int(r["pages"]),int(r["groups"]),
                    r["next"],*[int(r[k]) for k in ("uses","right","common","gain","same","any")]])
    for (src,seed),tests in cases.items():
        yield ["Fake" if seed else "Book",src,seed,60,0,len(tests),*max(tests,key=lambda r:r[7])]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/recipe-word-after.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("kind source trial available removed choices word pages groups next uses right common gain same any".split())
        wr.writerows(data)
    for key in ("Recipe","Fake","Book"):
        sub = [r for r in data if r[0]==key]
        print(key,len(sub),sum(r[-1]<=24 for r in sub),sum(r[-3]<=2 for r in sub))
        for r in sorted(sub,key=lambda r:r[-3])[:4]+sorted(sub,key=lambda r:-r[-3])[:2]:
            print(*r)
