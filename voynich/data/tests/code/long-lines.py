"""The two pages of f101 have lines about twice as long as the rest of the book. Do the habits of a line's end wait for its real end?

    python voynich/tools/long-lines.py

John Grove asked in November 1998. Words ending in m come mostly at the end of a line. If the writer were counting words or letters, they would also
come where a normal line stops, about the middle of these. Every line of f101r and f101v in two typed copies, with the place of each word in m, and
the same share on the other pages written the same way. Writes meaning/long-lines.tsv.
"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
WIDE = ("f101r", "f101v")


def main():
    rows = []
    for c, title in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy")):
        A = [l["w"] for l in T.copy(c) if l["page"] not in WIDE and T.CUR[l["page"]] == T.CUR[WIDE[0]]]
        inside = [w for l in A for w in l[:-1]]
        print(title, "other pages: end", f"{sum(l[-1][-1] == 'm' for l in A) / len(A):.1%} of {len(A)}", "inside", f"{sum(w[-1] == 'm' for w in inside) / len(inside):.1%} of {len(inside)}")
        n = {}
        for l in T.copy(c):
            if l["page"] in WIDE:
                n[l["page"]] = n.get(l["page"], 0) + 1
                at = [i + 1 for i, w in enumerate(l["w"]) if w[-1] == "m"]
                rows.append([title, l["page"], str(n[l["page"]]), str(len(l["w"])), ", ".join("last" if i == len(l["w"]) else str(i) for i in at) or "none", " ".join(l["w"])])
        mine = [r for r in rows if r[0] == title]
        print(title, "f101: lines", len(mine), "with m last", sum("last" in r[4] for r in mine), "m inside", [r[4] for r in mine if r[4] not in ("none", "last")])
    (T.grid.ROOT / "meaning/long-lines.tsv").write_text("# written by tools/long-lines.py\ntext\tpage\tline\twords\tm_at\tthe_line\n" + "\n".join("\t".join(r) for r in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
