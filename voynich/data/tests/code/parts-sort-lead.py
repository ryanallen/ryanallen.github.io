"""What is the small gap on the star pages? Four ways to look at what the order of words adds in the two-part sorter (parts-sort.py).

    python voynich/tools/parts-sort-lead.py FOLDER      FOLDER as in texts_all.py; our own fakes from sources/controls/hidden/hid2

order: across a space, less the same after words trade places on their page (6 times over), as in parts-sort.py. Then the same number
- one word further on: the end of a word against the start of the word after next. Letters three apart say little about each other, so a message
  should mostly be gone; a habit of looking like the words nearby should last;
- over the end of a line: the end of a line's last word against the start of the next line's first word, scored with what was learned inside lines.
  A message runs on over the line end; the joins of the Voynich don't. There are few such pairs, so this one is rough;
- with the words cut another way: in half, after the first sign, and before the last two signs.
For the Voynich in two typed copies, quimqu's five fakes and our five, on scribe 3's pages written the second way and on all pages written that way,
and for German hidden with 20 and 40 choices, as written and jumbled. Writes meaning/parts-sort-lead.tsv. With --back, the order again when
the last two or the last three signs of a word are known and words only trade with words that end in them: if the gap goes, the fitting of a word
to the one before looks further back than one sign. Writes meaning/parts-sort-lead-back.tsv. With --parts, prints the ends and starts
that stand together more often on scribe 3's pages than after the same pages are traded, and writes meaning/parts-sort-lead-parts.tsv.
"""
import collections, concurrent.futures as cf, csv, importlib, pathlib, random, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
PS, SC = importlib.import_module("parts-sort"), importlib.import_module("parts-sort-scribes")
Q, T = PS.Q, SC.T
K, TRADES = PS.GROUPS, 6
CUTS = {"half": lambda w: max(1, len(w) // 2), "after the first sign": lambda w: 1, "before the last two signs": lambda w: max(1, len(w) - 2)}


def cutter(P, rule):
    words = collections.Counter(w for page in P for l in page for w in l if len(w) > 1)
    if rule == "best":
        a, b = Q.cut(words)
        at = {w: max(range(1, len(w)), key=lambda i: a[w[:i]] * b[w[i:]]) for w in words}
    else:
        at = {w: CUTS[rule](w) for w in words}
    return lambda P: [[[(("start", w[:at[w]]), ("end", w[at[w]:])) if len(w) > 1 else None for w in l] for l in page if l] for page in P]


def traded(P, seed, back):
    """As in parts-sort.py, but a word only trades with words that end in the same BACK signs."""
    r, P = random.Random(seed), [[list(l) for l in page] for page in P]
    same = collections.defaultdict(list)
    for p, page in enumerate(P):
        for i, l in enumerate(page):
            for j, w in enumerate(l):
                same[p, w[0], w[-back:], 0 if j == 0 else 2 if j == len(l) - 1 else 1].append((i, j))
    for (p, *_), spots in same.items():
        ws = [P[p][i][j] for i, j in spots]
        r.shuffle(ws)
        for (i, j), w in zip(spots, ws):
            P[p][i][j] = w
    return P


def two(job):
    """The order again, with the last two and the last three signs of a word known, and trades only between words that end in them."""
    pages, name, P = job
    P = Q.tuned(Q.kit(P[0]), *P[1:], True) if isinstance(P, tuple) else P
    row, cut = [pages, name, str(sum(len(l) for page in P for l in page))], cutter(P, "best")
    for back in (1, 2, 3):
        real = run(cut(P), False, back)[0]
        row.append(f"{real - np.mean([run(cut(traded(P, s, back)), False, back)[0] for s in range(TRADES)]):.4f}")
    return row


def run(pages, far=True, back=1):
    """Across a space, one word further on, and over the end of a line: bits a pair on the pages kept back."""
    out = []
    for fold in range(5):
        tr = [page for p, page in enumerate(pages) if p % 5 != fold]
        te = [page for p, page in enumerate(pages) if p % 5 == fold]
        seen = collections.Counter(x for page in tr for l in page for w in l if w for x in w)
        ids = {s: {x: i + 1 for i, x in enumerate(sorted(x for x, c in seen.items() if c >= 3 and x[0] == s))} for s in ("start", "end")}
        last = {s: [("?",)] + [x[1][-back:] for x in ids[s]] for s in ids}
        S, E = lambda w: ids["start"].get(w[0], 0), lambda w: ids["end"].get(w[1], 0)
        inside = lambda pg: [(S(w), E(w)) for page in pg for l in page for w in l if w]
        near = lambda pg, d: [(E(a), S(b)) for page in pg for l in page for a, b in zip(l, l[d:]) if a and b]
        lines = lambda pg: [(E(a[-1]), S(b[0])) for page in pg for a, b in zip(page, page[1:]) if a[-1] and b[0]]

        def table(pairs, shape):
            X = np.zeros(shape)
            np.add.at(X, tuple(np.array(pairs).T), 1)
            return X
        ns, ne = len(ids["start"]) + 1, len(ids["end"]) + 1
        M, N = table(inside(tr), (ns, ne)), table(near(tr, 1), (ne, ns))
        gs, ge = PS.sort(M, N, last["start"], last["end"], K)
        g = lambda Tb, pairs: PS.gain(Tb, last["end"], ge, gs, K, pairs) / max(1, len(pairs))
        out.append((g(N, near(te, 1)), g(table(near(tr, 2), (ne, ns)), near(te, 2)) if far else 0, g(N, lines(te)) if far else 0))
    return np.mean(out, 0)


def one(job):
    pages, name, P = job
    P = Q.tuned(Q.kit(P[0]), *P[1:], True) if isinstance(P, tuple) else P
    row = [pages, name, str(sum(len(l) for page in P for l in page))]
    for rule in ("best", *CUTS):
        cut = cutter(P, rule)
        real = run(cut(P), rule == "best")
        traded = np.mean([run(cut(PS.traded(P, s)), rule == "best") for s in range(TRADES)], 0)
        row += [f"{x:.4f}" for x in (real - traded)[:3 if rule == "best" else 1]]
    return row


def parts():
    """Which ends and starts stand together on scribe 3's pages more than after trading."""
    hand = {q["page"]: q["hand"] for q in csv.DictReader(open(grid.ROOT / "pages/text-pages.tsv", encoding="utf-8"), delimiter="\t")}
    g = SC.voynich("ZL")
    P = [g[p] for p in g if p in T.DEV and T.CUR[p] == "B" and hand[p] == "3"]
    cut = cutter(P, "best")
    count = lambda P: collections.Counter((a[1], b[0]) for page in cut(P) for l in page for a, b in zip(l, l[1:]) if a and b)
    real, traded = count(P), collections.Counter()
    for s in range(40):
        traded.update(count(PS.traded(P, s)))
    eva = {v: k for k, v in PS.F.CUR.items()}  # back to the letters the typed copies use
    say = lambda x: "".join(eva.get(c, c) for c in x[1])
    rows = sorted(((real[k], traded[k] / 40, k) for k in set(real) | set(traded)), key=lambda q: -(q[0] - q[1]) / np.sqrt(q[1] + 1))
    out = [("end_of_a_word", "start_of_the_next", "times", "times_after_trading")] + [(say(k[0]), say(k[1]), str(a), f"{b:.1f}") for a, b, k in rows if a + b >= 5]
    (grid.ROOT / "meaning/parts-sort-lead-parts.tsv").write_text("# written by tools/parts-sort-lead.py --parts\n" + "\n".join("\t".join(q) for q in out) + "\n", encoding="utf-8", newline="\n")
    for q in out[:25] + out[-12:]:
        print(*q, sep="\t")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if "--parts" in sys.argv:
        return parts()
    hand = {q["page"]: q["hand"] for q in csv.DictReader(open(grid.ROOT / "pages/text-pages.tsv", encoding="utf-8"), delimiter="\t")}
    books = {"Voynich": SC.voynich("ZL"), "Voynich, second typed copy": SC.voynich("IT")}
    for f in sorted((grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt")):
        books["quimqu's fake " + f.stem[-1]] = SC.named(f)
    for f in sorted((grid.ROOT / "sources/controls/hidden/hid2").glob("my fake ?.txt")):
        books[f.stem] = SC.named(f)
    sets = {"second way, scribe 3": lambda p: T.CUR[p] == "B" and hand[p] == "3", "second way, all": lambda p: T.CUR[p] == "B"}
    jobs = [(s, n, [g[p] for p in g if p in T.DEV and keep(p)]) for s, keep in sets.items() for n, g in books.items()]
    T.cut.__defaults__ = (60000,)
    s = [c for page in T.bible(sys.argv[1])["Bible, German"] for l in page for w in l for c in re.sub(r"[\W\d_]", "", w)][:18000]
    V = [g for p, g in books["Voynich"].items() if p in T.DEV and T.CUR[p] == "B"]
    for n in (20, 40):
        for jumbled in (False, True):
            t = s[:]
            if jumbled:
                random.Random(5).shuffle(t)
            jobs.append(("a hidden book copying the second way", f"German, {n} choices" + (", jumbled" if jumbled else ""), (V, [t[i:i + 2] for i in range(0, len(t), 2)], n, 1)))
    back = "--back" in sys.argv
    rows = [("pages", "text", "words", "order", "order_two_signs_back", "order_three_signs_back") if back else ("pages", "text", "words", "order", "one_word_further", "over_a_line_end", *("order, cut " + c for c in CUTS))]
    with cf.ProcessPoolExecutor(12) as ex:
        for q in ex.map(two if back else one, jobs):
            rows.append(tuple(q))
            print(*q, sep="\t", flush=True)
    (grid.ROOT / ("meaning/parts-sort-lead-back.tsv" if back else "meaning/parts-sort-lead.tsv")).write_text("# written by tools/parts-sort-lead.py\n" + "\n".join("\t".join(q) for q in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
