"""Count explicit numbers in Penn notes and their drawing descriptions."""
import csv
import importlib
import re

import grid

pairs = importlib.import_module("plant-note-pairs")
numbers = re.compile(
    r"\d|\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|"
    r"sixteen|seventeen|eighteen|nineteen|twenty|du[aeio]|duo|due|duas|duos|tre|tres|tria|tri|"
    r"quatuor|qua[t]+ro|cinque|quinque|sei|sex|sette|septem|otto|octo|nove|novem|dieci|decem)\b",re.I)
# Reading of the numbered lines. A dose of two leaves gives no count for the plant.
counts = {"1v.a":("Kinds",2),"39v.a":("Kinds",2),"64r.b":("Leaves",2),
          "75v.a":("Kinds",3),"80v.b":("Kinds",2)}
outline = set("10v.b 27r.b 38v.a 39v.a 46v.a 46v.b 64r.b 75v.a 75v.b 76v.a 80v.b 97v.b".split())


def rows():
    drawings = {r["id"]:r for r in grid.read_tsv(grid.ROOT/"erbario/erbario.tsv")}
    for key,_,lines in pairs.inputs():
        p = drawings[key]
        if "style" in p:
            assert (p["style"]=="ink-outline-added")==(key in outline)
        hits = [r["line"] for r in lines if numbers.search(r["english"]+" "+r["transcription"])]
        kind,n = counts.get(key,("-",0))
        assert not n or hits
        drawn = []
        for field,part in (("leaves","leaves"),("root","plants")):
            m = re.match(r"^(two|three)\b.*?\b"+part+r"\b",p[field])
            drawn.append({"two":2,"three":3}[m[1]] if m else 0)
        ok = n>0 and n==drawn[int(kind=="Kinds")]
        yield [key,int(key in outline)," ".join(hits) or "-",kind,n,*drawn,int(ok)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-note-counts.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("plant outline lines kind number leaves plants match".split())
        wr.writerows(data)
    for r in data:
        if any(r[4:]):
            print(*r)
    print("screened",sum(len(r[2].split()) for r in data if r[2]!="-"))
    for pool in (data,[r for r in data if r[1]]):
        # Place the two distinctive descriptions. No drawing describes two plants.
        assert sum(r[5]==2 for r in pool)==sum(r[6]==3 for r in pool)==1
        assert not any(r[6]==2 or (r[5] and r[6]) for r in pool)
        ways = [int(a[3]=="Leaves" and a[4]==2)+int(b[3]=="Kinds" and b[4]==3)
                for a in pool for b in pool if a!=b]
        print(len(pool),len(ways),[ways.count(i) for i in range(3)])
