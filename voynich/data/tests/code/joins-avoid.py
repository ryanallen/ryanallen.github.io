"""Do all five writers avoid the same word joins? Visible_Judge1104 on Reddit says so.

    python voynich/tools/joins-avoid.py

A join is the last letter of a word and the first letter of the next one in its line. For each writer (Lisa Fagin Davis's five): how often each
join comes, against how often it would if the same words on the same pages fell in random order (200 times). A join is avoided when it comes less
than half as often as that, and favored at more than one and a half times. Only joins expected at least 5 times. For each pair of writers: of the
joins one avoids, how many the other has below chance and above it, and how well all their joins go together (correlation of the logs). The same in
the second typed copy, and in a control: two random halves of the same writer's pages. Writes meaning/joins-avoid.tsv and
meaning/joins-avoid-list.tsv.
"""
import collections, csv, importlib, itertools, pathlib, random, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT = T.grid.ROOT
LC = importlib.import_module("line-code")
LEAST, MIXES = 5, 200


def joins(P):
    """{join: (count, expected)} for a list of pages of lines."""
    r, real, luck = random.Random(6), collections.Counter(), collections.Counter()
    for p in P:
        real.update((a[-1], b[0]) for l in p for a, b in zip(l, l[1:]))
        ws = [w for l in p for w in l]
        for _ in range(MIXES):
            r.shuffle(ws)
            it = iter(ws)
            for l in p:
                m = [next(it) for _ in l]
                luck.update((a[-1], b[0]) for a, b in zip(m, m[1:]))
    return {k: (real[k], v / MIXES) for k, v in luck.items() if v / MIXES >= LEAST}


def compare(a, b):
    both = [k for k in a if k in b]
    r = lambda x, k: (x[k][0] + .5) / (x[k][1] + .5)
    few = [k for k in both if r(a, k) < .5]
    x, y = [np.log([r(q, k) for k in both]) for q in (a, b)]
    return len(both), len(few), sum(r(b, k) < 1 for k in few), sum(r(b, k) < .5 for k in few), float(np.corrcoef(x, y)[0, 1]) if len(both) > 5 else float("nan")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    hand = {q["page"]: q["hand"] for q in csv.DictReader((l for l in open(ROOT / "pages/holdout.tsv", encoding="utf-8") if l[0] != "#"), delimiter="\t")}
    rows, table = [], []
    for c, title in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy")):
        P = collections.defaultdict(lambda: collections.defaultdict(list))
        for l in T.copy(c):
            P[hand[l["page"]]][l["page"]].append([LC.voynich(w) for w in l["w"]])
        J = {h: joins(p.values()) for h, p in P.items() if h in "12345"}
        for a, b in itertools.permutations(sorted(J), 2):
            rows.append((title, f"writer {a}", f"writer {b}", *compare(J[a], J[b])))
        for h in "123":
            q = list(P[h].values())
            random.Random(1).shuffle(q)
            rows.append((title, f"writer {h}, half the pages", f"writer {h}, the other half", *compare(joins(q[::2]), joins(q[1::2]))))
        if c == "ZL":
            for k in sorted({k for j in J.values() for k in j}):
                table.append([" then ".join(k)] + [f"{J[h][k][0]} of {J[h][k][1]:.0f}" if h in J and k in J[h] else "" for h in "12345"])
    with open(ROOT / "meaning/joins-avoid.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/joins-avoid.py\ntext\tone\tother\tjoins\tavoided\tbelow_chance_too\tavoided_too\ttogether\n")
        for q in rows:
            f.write("\t".join(str(x) if not isinstance(x, float) else f"{x:.2f}" for x in q) + "\n")
            print(*(x if not isinstance(x, float) else f"{x:.2f}" for x in q), sep=" | ")
    with open(ROOT / "meaning/joins-avoid-list.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/joins-avoid.py\njoin\twriter_1\twriter_2\twriter_3\twriter_4\twriter_5\n" + "\n".join("\t".join(q) for q in table) + "\n")


if __name__ == "__main__":
    main()
