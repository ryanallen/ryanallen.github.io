
"""Could the Voynich be real text with the letters of each line put in another order, then swapped one for one?

    python voynich/tools/line-scramble.py FOLDER          FOLDER as in texts_all.py

How much of the guesswork about a letter goes away once the letter before it in the word is known (mutual information as a share of the second
letter's entropy, less the same with the second letters mixed inside the page). Swapping letters one for one can not change it, and giving a letter
several signs can not raise what a letter tells about the next one, so a scrambled text must reach the Voynich's share by its order alone. Latin, Italian and
German Bibles, whose words keep their lengths: as written, each line backwards, every other letter first, by columns under one key of eight for
the whole book, a new random order for each line, and each word's letters in alphabetical order. Voynich letters are the ones Currier used.
If the letters of each word were put in alphabetical order, there is one order of the alphabet that every word keeps to. The last measure looks for
the order that fits the most words of three letters or more (best of 12 climbs, moving one letter at a time) on half the pages, and gives how many
words on the other half keep to it. The one after it needs no search: words of three letters or more where a letter comes back after a different one
(oro), which can not happen in alphabetical order, whatever the alphabet. Jeff Haley raised sorted words on the mailing list on 19 March 2008, and
Bradley Hauer and Grzegorz Kondrak measured how close Voynich words come to one order in 2016 (aclanthology.org/Q16-1006).
Writes meaning/line-scramble.tsv.
"""
import collections, importlib, math, pathlib, random, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
F = importlib.import_module("firth-parts")
KEY = [3, 7, 1, 5, 0, 6, 2, 4]
WAYS = {"as written": lambda s, r: s, "each line backwards": lambda s, r: s[::-1], "every other letter first": lambda s, r: s[::2] + s[1::2],
        "by columns, one key": lambda s, r: [c for k in KEY for c in s[k::8]], "a new random order each line": lambda s, r: r.sample(s, len(s))}


def share(pages, r):
    """pages: [[line: [word: [letters]]]]. The share inside words, and across the spaces."""
    I = [(p, a, b) for p, page in enumerate(pages) for l in page for w in l for a, b in zip(w, w[1:])]
    X = [(p, v[-1], w[0]) for p, page in enumerate(pages) for l in page for v, w in zip(l, l[1:])]
    out = []
    for Q in (I, X):
        Q = r.sample(Q, min(len(Q), 9000))
        c = collections.Counter(b for _, _, b in Q)
        out.append(100 * F.told(Q, r) / -sum(v / len(Q) * math.log2(v / len(Q)) for v in c.values()))
    return out


def ordered(pages, r):
    """How many words of three letters or more keep to the one order of letters that fits best, in percent."""
    half = [collections.Counter(tuple(w) for page in pages[i::2] for l in page for w in l if len(w) > 2) for i in (0, 1)]
    pairs = collections.Counter()
    for w, n in half[0].items():
        for a, b in zip(w, w[1:]):
            if a != b:
                pairs[a, b] += n
    names, best = sorted({c for h in half for w in h for c in w}), None
    keeps = lambda at, h: sum(n for w, n in h.items() if all(at[a] <= at[b] for a, b in zip(w, w[1:]))) / sum(h.values())
    for _ in range(12):
        o, better = r.sample(names, len(names)), True
        while better:
            better = False
            for c in r.sample(names, len(names)):
                rest = [x for x in o if x != c]
                s = [sum(pairs[c, x] for x in rest)]
                for x in rest:
                    s.append(s[-1] - pairs[c, x] + pairs[x, c])
                i = o.index(c)
                j = max(range(len(s)), key=s.__getitem__)
                if s[j] > s[i]:
                    o, better = rest[:j] + [c] + rest[j:], True
        at = {c: i for i, c in enumerate(o)}
        k = keeps(at, half[0])
        if best is None or k > best[0]:
            best = k, at
    return 100 * keeps(best[1], half[1])


def back(pages):
    """The words of three letters or more where a letter comes back after a different one: their share in percent, and the commonest."""
    W = collections.Counter(tuple(w) for page in pages for l in page for w in l if len(w) > 2)
    B = {w: n for w, n in W.items() if any(w[i] in w[i + 2:] and w[i + 1] != w[i] for i in range(len(w) - 2))}
    return 100 * sum(B.values()) / sum(W.values()), sorted(B.items(), key=lambda q: -q[1])[:8]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    T, r, rows = importlib.import_module("texts_all"), random.Random(1), []

    def add(name, way, pages):
        i, x = share(pages, r)
        rows.append((name, way, f"{i:.1f}", f"{x:.1f}", f"{ordered(pages, r):.0f}", f"{back(pages)[0]:.0f}"))
        print(*rows[-1], *(("".join(w), n) for w, n in back(pages)[1]), sep="\t", flush=True)
    code = lambda P: [[[[F.CUR.get(u, "*") for u in grid.currier_signs(w)] for w in l] for l in page] for page in P]
    for c, name in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy")):
        for way, said in (("A", "first way"), ("B", "second way")):
            add(f"{name}, {said}", "as written", code(T.pages([l for l in T.copy(c) if l["page"] in T.DEV and T.CUR[l["page"]] == way])))
    H = importlib.import_module("hidden-letters")
    for f in sorted((grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt")):
        add(f"fake {f.stem[-1]}", "as written", code(H.book(f, set(T.DEV))[0]))
    T.cut.__defaults__ = (60000,)
    for name, pages in T.bible(sys.argv[1]).items():
        if name not in ("Bible, Latin", "Bible, Italian", "Bible, German"):
            continue
        P = [[[q for q in (re.sub(r"[\W\d_]", "", w.lower()) for w in l) if q] for l in page] for page in pages]
        for way, f in WAYS.items():
            out = []
            for page in P:
                out.append([])
                for l in page:
                    s, at, line = f([c for w in l for c in w], r), 0, []
                    for w in l:
                        line.append(s[at:at + len(w)])
                        at += len(w)
                    out[-1].append(line)
            add(name, way, out)
        add(name, "letters of each word in alphabetical order", [[[sorted(w) for w in l] for l in page] for page in P])
    (grid.ROOT / "meaning/line-scramble.tsv").write_text("# written by tools/line-scramble.py\n" + "\n".join("\t".join(q) for q in [("text", "order", "inside", "across", "one_order", "letter_comes_back"), *rows]) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

