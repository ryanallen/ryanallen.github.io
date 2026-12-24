"""Do the Voynich's lines rhyme, the way lines of old German verse do?

    python -X utf8 voynich/tools/line-rhyme.py FOLDER          FOLDER as in texts_all.py

The owner, 24 December 2026: the Voynich's lines start over the way lines of old German poems and Tibetan verse do, so does anything else
about German poems show up in it? Rhyme is the plainest thing a poem's lines do. For every page: the ending of a line is the last two letters
of its last word (lines of three words or more). Counted: how often two lines one after the other have the same ending but not the same last
word, and the same for lines two apart (for verse that rhymes every other line). Against the same count with the page's lines in random order,
20 times, which is what the page's common endings give without any rhyme. Writes meaning/line-rhyme.tsv.
First to look at this on the Voynich: Wayne Durden on the list, 25 March 2005; MarcoP on the forum, 23 August 2018 (thread 2458), page by page.
"""
import importlib, pathlib, random, statistics, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
SC = importlib.import_module("parts-sort-scribes")
LS = importlib.import_module("line-self")
T = SC.T
ROOT = pathlib.Path(__file__).resolve().parents[1]


def ends(page):
    """For each line of three words or more: (its last word, the last two letters of that word)."""
    return [(tuple(l[-1]), tuple(l[-1][-2:])) for l in page if len(l) >= 3]


def rate(E, gap):
    n = same = 0
    for a, b in zip(E, E[gap:]):
        n += 1
        same += a[1] == b[1] and a[0] != b[0]
    return same, n


def rhyme(pages, r, gap):
    real = [rate(ends(p), gap) for p in pages]
    same, n = sum(x for x, _ in real), sum(y for _, y in real)
    mixed = []
    for _ in range(20):
        s = 0
        for p in pages:
            E = ends(p)
            r.shuffle(E)
            s += rate(E, gap)[0]
        mixed.append(s / max(1, n))
    return n, same / max(1, n), statistics.mean(mixed)


def books(folder):
    out = []
    for c, name in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy")):
        g = SC.voynich(c)
        for way, label in (("A", "first way"), ("B", "second way")):
            out.append((name, label, [g[p] for p in g if p in T.DEV and T.CUR[p] == way]))
    for f in LS.FAKES:
        g = SC.named(f)
        for way, label in (("A", "first way"), ("B", "second way")):
            out.append((("quimqu's fake " if "scribe_seed" in f.name else "my fake ") + f.stem[-1], label, [g[p] for p in g if p in T.DEV and T.CUR[p] == way]))
    for k, v in T.rem(folder).items():
        out.append(("German, " + ("verse" if k.startswith("V") else "not verse") + ": " + k[2:], "", v))
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    r = random.Random(5)
    rows = [("book", "pages", "pairs of lines next to each other", "same ending, different word (%)", "the same with the page's lines in random order (%)", "times as many",
             "lines two apart: same ending (%)", "lines two apart, random order (%)", "two apart: times as many")]
    for name, way, P in books(sys.argv[1]):
        n, a, b = rhyme(P, r, 1)
        if n < 300:
            continue
        _, c, d = rhyme(P, r, 2)
        rows.append((name, way, n, f"{100 * a:.1f}", f"{100 * b:.1f}", f"{a / b:.2f}" if b else "", f"{100 * c:.1f}", f"{100 * d:.1f}", f"{c / d:.2f}" if d else ""))
        print(*rows[-1], sep=" | ", flush=True)
    (ROOT / "meaning/line-rhyme.tsv").write_text("# written by tools/line-rhyme.py\n" + "\n".join("\t".join(map(str, q)) for q in rows) + "\n", encoding="utf-8", newline="\n")
    print("line-rhyme", len(rows) - 1, "rows")


if __name__ == "__main__":
    main()
