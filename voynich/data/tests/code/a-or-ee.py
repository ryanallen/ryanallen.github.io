"""Are a and ee one letter, written one way or the other by the stroke that comes next? Jacques Guy's claim (mailing list, 27 February 2003).

    python voynich/tools/a-or-ee.py

His words: a, "which ends with a slanting, straight stroke, occurs before letters which start with a slanting, straight stroke", and ee, "which
ends with a c-like curved stroke, occurs before letters which start with a c-like curved stroke". For every a and every ee inside a word of the
working pages (EVA letters, ZL's typed copy; an ee is two e in a row with no third): the letter that comes next, and the stroke that letter starts
with as tools/strokes.py classes it (a c-curve, an i-stroke, a tall stroke). Then the test of one letter: for every pair of words that differ
only in having a or ee at one place, with what comes after it the same, how many such pairs there are and how common each side is. If the two
are one letter picked by the next stroke, a goes before i-strokes, ee before curves, and no pair of words differs only in them. Writes
meaning/a-or-ee.tsv.
"""
import collections, importlib, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
SC = importlib.import_module("parts-sort-scribes")
T = SC.T
START = {**dict.fromkeys("odysace", "c-curve"), **dict.fromkeys("inmlrj", "i-stroke"), **dict.fromkeys("ktpf", "tall")}
START["ch"], START["sh"] = "c-curve", "c-curve"


def words(copy):
    cur = importlib.import_module("parts-sort").F.CUR
    eva = {v: k for k, v in cur.items()}
    g = SC.voynich(copy)
    return {way: ["".join(eva.get(c, c) for c in w) for p in g if p in T.DEV and T.CUR[p] == way for l in g[p] for w in l] for way in "AB"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = [("typed copy", "pages", "what", "letter or stroke that comes next", "after a", "after ee", "share after a (%)", "share after ee (%)")]
    for copy, said in (("ZL", "first"), ("IT", "second")):
        for way, pages in (("B", "second way"), ("A", "first way")):
            W = words(copy)[way]
            nxt = {"a": collections.Counter(), "ee": collections.Counter()}
            for w in W:
                for m in re.finditer(r"a|(?<!e)ee(?!e)", w):
                    rest = w[m.end():]
                    n = "end of the word" if not rest else rest[:2] if rest[:2] in ("ch", "sh") else rest[0]
                    nxt[m[0]][n] += 1
            ta, te = sum(nxt["a"].values()), sum(nxt["ee"].values())
            stroke = {"a": collections.Counter(), "ee": collections.Counter()}
            for k in nxt:
                for n, c in nxt[k].items():
                    stroke[k][START.get(n, n if n == "end of the word" else "other")] += c
            for n in sorted(set(stroke["a"]) | set(stroke["ee"]), key=lambda n: -(stroke["a"][n] + stroke["ee"][n])):
                rows.append((said, pages, "stroke", n, str(stroke["a"][n]), str(stroke["ee"][n]), f"{100 * stroke['a'][n] / ta:.1f}", f"{100 * stroke['ee'][n] / te:.1f}"))
            for n in sorted(set(nxt["a"]) | set(nxt["ee"]), key=lambda n: -(nxt["a"][n] + nxt["ee"][n])):
                rows.append((said, pages, "letter", n, str(nxt["a"][n]), str(nxt["ee"][n]), f"{100 * nxt['a'][n] / ta:.1f}", f"{100 * nxt['ee'][n] / te:.1f}"))
            C = collections.Counter(W)
            pairs = sorted(((C[w], C[v], w, v) for w in C for m in re.finditer(r"a", w) for v in [w[:m.start()] + "ee" + w[m.end():]] if v in C and not re.search(r"eee", v)), reverse=True)
            both = sum(min(a, b) for a, b, _, _ in pairs)
            rows.append((said, pages, "pairs of words that differ only in a or ee", f"{len(pairs)} pairs; the commonest: " + ", ".join(f"{w} {a} and {v} {b}" for a, b, w, v in pairs[:8]), str(sum(a for a, _, _, _ in pairs)), str(sum(b for _, b, _, _ in pairs)), "", ""))
            print(*rows[-1], sep="\t")
            for q in rows:
                if q[0] == said and q[1] == pages and q[2] == "stroke":
                    print(*q, sep="\t")
    (grid.ROOT / "meaning/a-or-ee.tsv").write_text("# written by tools/a-or-ee.py\n" + "\n".join("\t".join(q) for q in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
