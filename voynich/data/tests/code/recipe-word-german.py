"""Check next-word guesses in real columns of German prose and verse."""
from collections import Counter
import csv
import importlib
import grid

stack = importlib.import_module("stack-check")
prior = importlib.import_module("plant-word-after")


def books():
    for path in sorted((grid.ROOT/"sources/corpora/rem").glob("*.xml")):
        label,pages = stack.german(path,True)
        if not label:
            continue
        columns = [[w for line in p for w in line] for p in pages]
        eligible = [ws[:40] for ws in columns if len(ws)>=40]
        if len(eligible)<60:
            continue
        text = [w for ws in columns for w in ws][:2400]
        kind = "Prose" if label.startswith("German prose") else "Verse"
        yield kind,path.stem,len(eligible),"Columns",eligible[:60]
        yield kind,path.stem,len(eligible),"Run",[text[j:j+40] for j in range(0,len(text),40)]


def rows():
    for kind,src,count,unit,entries in books():
        assert len(entries)==60 and all(len(ws)==40 for ws in entries)
        totals = Counter(w for ws in entries for w in ws)
        tests = list(prior.measure(entries))
        picked = max(tests,key=lambda r:r[7]) if tests else ["-",0,0,"-",0,0,0,0,499,499]
        yield [kind,src,count,unit,len(totals),sum(n==1 for n in totals.values()),len(tests),*picked]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/recipe-word-german.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("kind source columns part types singles choices word pages groups next uses right common gain same any".split())
        wr.writerows(data)
    for kind in ("Prose","Verse"):
        for unit in ("Columns","Run"):
            sub = [r for r in data if r[0]==kind and r[3]==unit]
            print(kind,unit,len(sub),sum(r[-1]<=24 for r in sub),sum(r[-3]<=2 for r in sub),
                  sorted(r[-3] for r in sub))
            for r in sorted(sub,key=lambda r:r[-3])[:2]:
                print(*r)
