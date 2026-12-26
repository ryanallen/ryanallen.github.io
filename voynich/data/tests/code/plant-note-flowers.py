"""Check Italian flower words against the flower descriptions in Penn LJS 419."""
import csv
import importlib
from math import comb
import re

import grid

pairs = importlib.import_module("plant-note-pairs")
target = re.compile(r"\b(?:fior\w*|flor\w*|frut\w*|bacc\w*)\b",re.I)


def rows():
    drawings = {r["id"]:r for r in grid.read_tsv(grid.ROOT/"erbario/erbario.tsv")}
    for key,_,lines in pairs.inputs():
        p = drawings[key]
        desc = p["flower"]
        raw = re.sub(r"-\s*\n","","\n".join(r["transcription"] for r in lines)).lower()
        clean = re.sub(r"\[[^\]]*\]"," ",raw)
        hits = target.findall(clean)
        assert set(hits)<={"fiore","fiori"}
        literal = "fiori" in hits
        color = next((c for w,c in (("biachi","white"),("zaleti","yellow"))
                      if "fiori "+w in clean),"-")
        pic = pairs.terms(desc)
        yield [key," ".join(hits) or "-",int(literal),color,int("flower" in pic),
               int("fruit" in pairs.terms(desc+" "+p["fruit"])),int("flower" in pic and color in pic),
               desc or "-",p["fruit"] or "-"]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-note-flowers.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("plant forms literal color flower fruit same description other".split())
        wr.writerows(data)
    for r in data:
        if r[1]!="-":
            print(*r)
    n = len(data)
    m = sum(r[4] for r in data)
    for group in ([r for r in data if r[1]!="-"],[r for r in data if r[2]]):
        k = len(group)
        a = sum(r[4] for r in group)
        print(n,m,k,a,m*k/n,sum(comb(m,i)*comb(n-m,k-i) for i in range(a,k+1)),comb(n,k))
    for c in ("yellow","white"):
        print(c,sum(c in pairs.terms(r[7]) and r[4] for r in data))
