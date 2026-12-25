"""Where else do the two Voynich words of the line on 17r stand, and how close is the closest pair?

    python -X utf8 voynich/tools/note-17r.py          writes meaning/note-17r.tsv

Every page, label and ring of three typed copies, the note itself and the last page left out. The first word's last letter is lost, so
every ending is tried. A change is one letter added, dropped or swapped. The last rows: other pairs of a rare long word (used once or
twice, six letters or more) and a rare three-letter word (2 to 10 uses), and how many have a pair elsewhere two changes away or closer;
those pairs are drawn from the working pages. The owner asked for the whole book on 24 December 2026, so the saved pages are searched
here, and only their matching words are written out.
"""
import collections, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
ROOT = pathlib.Path(__file__).resolve().parents[1]
COPIES = (("First typed copy (ZL)", "ZL3b-n.txt"), ("Second typed copy (IT)", "data/IT2a-n.txt"), ("Third typed copy (RF)", "data/RF1b-e.txt"))


def plain(t):
    t = t.replace("@152;", "d").replace("@221;", "o").replace("@222;", "y").replace("@176;", "k")
    return [x for x in grid.words_of(grid.clean(t), False) if x]


def changes(a, b):
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q = [i]
        for j, y in enumerate(b, 1):
            q.append(min(p[j] + 1, q[-1] + 1, p[j - 1] + (x != y)))
        p = q
    return p[-1]


def main():
    assert changes("oteeeor", "oteeor") == 1 and changes("aim", "aiin") == 2 and changes("aim", "am") == 1
    saved = {l.split("\t")[0] for l in (ROOT / "pages/holdout.tsv").read_text(encoding="utf-8").splitlines() if l.rstrip().endswith("final")}
    rows = []
    for name, f in COPIES:
        n, pairs, single = collections.Counter(), [], []
        for t in (ROOT / "sources/voynich-nu" / f).read_text(encoding="utf-8", errors="replace").splitlines():
            q = re.match(r"<([^.>]+)\.([^>]*)>\s*(.*)", t)
            if not q or q[1] == "f116v" or (q[1] == "f17r" and "@L" in q[2]):
                continue
            w = plain(q[3])
            n.update(w)
            pairs += [(q[1], a, b) for a, b in zip(w, w[1:])]
            single += [(q[1], x, i == len(w) - 1) for i, x in enumerate(w)]
        near = {}
        for p, a, b in pairs:
            d = min(changes(a, "oteeeo" + e) for e in ("", "r", "s", "l", "d", "n", "m", "y")) + changes(b, "aim")
            if d <= 2:
                near[p, a, b] = d
        for (p, a, b), d in sorted(near.items(), key=lambda x: x[1]):
            rows.append((name, "Two words like them, side by side", p[1:], f"{a} {b}", d))
        for p, x, last in single:
            if x == "aim":
                rows.append((name, "aim by itself" + (", last on its line" if last else ""), p[1:], x, ""))
            if re.fullmatch("oteeeo.?", x):
                rows.append((name, "oteeeo and up to one more letter", p[1:], x, ""))
        C = [x for x in pairs if n[x[1]] <= 2 and len(x[1]) >= 6 and 2 <= n[x[2]] <= 10 and len(x[2]) == 3 and x[0] not in saved]
        hit = sum(any(q != p and changes(a, c) + changes(b, d) <= 2 for q, c, d in pairs if abs(len(a) - len(c)) < 3 and abs(len(b) - len(d)) < 3) for p, a, b in C)
        rows.append((name, "Other pairs of rare words with a match this close", "", f"{hit} of {len(C)}", ""))
    with open(ROOT / "meaning/note-17r.tsv", "w", encoding="utf-8", newline="\n") as o:
        o.write("# written by tools/note-17r.py\ntext\twhat\tpage\twords\tchanges\n")
        for r in rows:
            o.write("\t".join(map(str, r)) + "\n")
            print(*r, sep=" | ")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
