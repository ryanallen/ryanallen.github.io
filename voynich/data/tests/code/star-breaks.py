"""Compare divisions suggested by the margin stars on working 108v."""
from collections import defaultdict
import csv
import importlib

import grid
import texts_all
p="f108v"
assert p in texts_all.WORKING_PAGES
folder = grid.ROOT/"sources/voynich-nu/data"
def sources():
    yield "ZL",(grid.TEXT/(p+".txt")).read_text(encoding="utf8").splitlines()
    yield "IT",texts_all.working_lines(folder/"IT2a-n.txt",{p})
    yield "RF",texts_all.working_lines(folder/"RF1b-e.txt",{p})

lone = importlib.import_module("star-lone")


def starts():
    out = {}
    for name,lines in sources():
        lines = [l for l in lines if l.startswith("<"+p+".") and "P" in l.split(">")[0]]
        assert len(lines)==53
        out[name] = [i for i,l in enumerate(lines,1) if "<%>" in l]
        assert [i for i,l in enumerate(lines,1) if "<$>" in l]==[i-1 for i in out[name][1:]]+([53] if out[name] else [])
    assert out["RF"]==[]
    return out


def divisions():
    tags = starts()
    yield "Layout",tags["ZL"]
    yield "IT",tags["IT"]
    yield "Long",tags["ZL"]+[34]
    for first in (33,34):
        for last in ([],[53]):
            yield "Stars",tags["ZL"]+[first,36,39,42,45,48,50]+last


def rows():
    sheet,_ = importlib.import_module("star-sheet-fake").aside.setup()
    paragraph = lone.para.paragraphs()
    ref = {(r["source"],r["spaces"]):r for r in grid.read_tsv(grid.ROOT/"meaning/star-lone.tsv")
           if r["unit"]=="Paragraph" and r["omit"]=="-"}
    for name,space,pages,_,_ in lone.para.sites.sources():
        for tag,lines in divisions():
            groups = defaultdict(list)
            for page,s in sorted(sheet.items()):
                for l,_,a in pages[page]:
                    heading = paragraph[l]
                    if page==p:
                        n = int(l.split(".")[1])
                        heading = p+"."+str(max(j for j in lines if j<=n))
                        if tag=="Layout":
                            assert heading==paragraph[l]
                    groups[s,heading].append([w in lone.pair for w in a])
            units = defaultdict(dict)
            for (s,l),parts in groups.items():
                units[s][l] = lone.unit(parts)
            scores = lone.result(units)
            if tag=="Layout":
                assert scores[-1]==float(ref[name,space]["wins"])
            where = " ".join(f"{l.split('.')[1]}/{v[0]}" for u in units.values() for l,v in u.items()
                             if l.startswith(p+".") and v[0])
            yield [name,space,tag," ".join(map(str,lines)),where or "-",scores[4],scores[5],scores[6],*scores[-2:]]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-breaks.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces rule starts where total high mean hits wins".split())
        wr.writerows(data)
    for r in data:
        if r[1]=="Closed":
            print(*r)
