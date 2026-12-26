"""Check the effect of the Latin headings on groups of four entries."""
from random import Random
import csv
import importlib
import re
import grid

four = importlib.import_module("plant-four")


def text():
    groups = []
    for line in (grid.ROOT/"sources/controls/alchemical-herbal-ponzi.src").read_text(encoding="utf8").splitlines():
        if line.startswith("@section 2 "):
            groups.append(([],[]))
        elif line.startswith("@section 3 "):
            which = 0 if "{tt}" in line else 1
        elif groups and line.startswith("  "):
            groups[-1][which].extend(four.endings.words(re.sub(r"\{.*?\}", " ", line)))
    return groups


def rows():
    groups = text()
    full = [head+body for head,body in groups]
    assert full==next(four.endings.herbals())[1]
    with (grid.ROOT/"meaning/plant-four.tsv").open(encoding="utf8") as f:
        original = [r for r in csv.DictReader(f,delimiter="\t") if r["rule"]=="Latin"]
    for result,old in zip(four.scores(full),original,strict=True):
        assert result[0]==old["part"] and result[1]==int(old["n"])
        assert [round(t,5) for t in result[2:]]==[float(old[k]) for k in ("actual","near","far","drop","gain")]
        yield ["Original",result[0],result[1],*[round(t,5) for t in result[2:]]]
    pairs = [(head,body) for head,body in groups if len(body)>=40][:72]
    assert len(pairs)==72
    heads,bodies = zip(*pairs)
    mixed = list(heads)
    Random(814).shuffle(mixed)
    for label,titles in [("With",heads),("Without",[[] for _ in pairs]),("Mixed",mixed)]:
        for r in four.scores([h+b for h,b in zip(titles,bodies)]):
            yield [label,r[0],r[1],*[round(t,5) for t in r[2:]]]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-four-headings.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule part chapters actual near far drop gain".split())
        wr.writerows(data)
    for r in data:
        print(*r)
