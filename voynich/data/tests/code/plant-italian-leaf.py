"""Count leaf words in dated herbal notes tied to a single drawing."""
from collections import Counter,defaultdict
import csv
import re

import grid

forms = set("foia foie foglia foglie folium folia folii folio foliorum foliis folijs".split())


def rows():
    folder = grid.ROOT/"erbario"
    drawings = {r["id"]:r for r in grid.read_tsv(folder/"erbario.tsv")}
    notes = defaultdict(list)
    for line in grid.read_tsv(folder/"erbario-text.tsv"):
        if line["line"].isdigit() and line["of"] in drawings:
            notes[line["of"]].append((int(line["line"]),line["transcription"]))
    for key,p in drawings.items():
        if key not in notes:
            continue
        raw = "\n".join(t for _,t in sorted(notes[key]))
        raw = re.sub(r"-\s*\n","",raw).lower()
        text = re.sub(r"\[[^\]]*\]"," ",raw)
        words = re.findall(r"[^\W\d_]+",text)
        if not words:
            continue
        hits = [w for w in words if w in forms]
        large = bool(re.search(r"\b(?:large|huge|giant)\b",p["leaves"],re.I))
        very = bool(re.search(r"\b(?:very large|huge|giant)\b",p["leaves"],re.I))
        yield [key,int(large),int(very),len(words),len(hits)," ".join(hits) or "-",p["leaves"]]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-italian-leaf.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("plant large very words hits forms description".split())
        wr.writerows(data)
    print(len(data),Counter(w for r in data for w in r[5].split() if w!="-"))
    for col in (1,2):
        for flag in (0,1):
            group = [r for r in data if r[col]==flag]
            print(col,flag,len(group),sum(r[3] for r in group),sum(r[4] for r in group),sum(r[4]>0 for r in group))
    for r in data:
        if r[1]:
            print(*r)
