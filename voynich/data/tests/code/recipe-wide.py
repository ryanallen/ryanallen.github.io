"""Look for unusually widely spread words in the Graz recipe collection."""
import csv
import importlib
import xml.etree.ElementTree as ET

import grid

wide = importlib.import_module("plant-wide")
nim = importlib.import_module("note-so-nim")


def recipes(path,strip):
    body = ET.parse(path).find(".//{*}body")
    for seg in body.findall("./{*}ab/{*}seg"):
        words = nim.words(seg)
        removed = 0
        if strip:
            for el in seg.iter():
                if el.get("type") in {"heading","heding","headin"} or el.get("style")=="heading":
                    title = nim.words(el)
                    if title and words[:len(title)] == title:
                        removed = len(title)
                        words = words[removed:]
                        break
        yield words,removed


def rows():
    for path in sorted((grid.ROOT/"sources/corpora/corema").rglob("*.xml")):
        for mode in ("Full","Body"):
            eligible = [(w,n) for w,n in recipes(path,mode=="Body") if len(w)>=40]
            if len(eligible)<28:
                continue
            take = eligible[:min(76,len(eligible)//4*4)]
            yield [path.stem,mode,len(eligible),sum(n>0 for w,n in take),*wide.score([w for w,n in take])]


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/recipe-wide.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("book mode available removed n lead copies chapter expected gap all place".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    for mode in ("Full","Body"):
        part = [r for r in data if r[1]==mode]
        print(mode,len(part),[r[0] for r in part if max(r[-2:])<50],
              [r[0] for r in part if min(r[-2:])>=500])
        print([(r[0],r[4],r[5],*r[-2:]) for r in part])
