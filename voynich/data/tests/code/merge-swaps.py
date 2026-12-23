"""Made up, or a code with more than one sign for a letter?

    python voynich/tools/merge-swaps.py FOLDER BOOKS      FOLDER as in texts_all.py; BOOKS: a folder of coded books and fakes (piece-codes.py)

steady-swaps.py finds pairs of letters picked as if by a coin toss, in the Voynich, in a made-up text (Liber Loagaeth) and in Latin put in a code
where a letter has two signs. If two signs stand for one letter, writing them as one sign takes the choice away and the words under it should act
like a language again: the order of the words should matter more (word-order.py). If the words are made up, joining letters brings nothing back.

Join, one pair at a time, the two letters whose swap is closest to a coin toss over all places in the word together (score under LIMIT, 8 rests
or more), until none is left or half the letters are gone. Then measure word order before and after. Joining any letters makes words more alike, so
the same number of joins is also done with pairs picked at random, five times. gain = after the joins less before; the test is gain against the
random joins. 40,000 letters of every text (Loagaeth: all it has, and everything again at that length). Writes meaning/merge-swaps.tsv.
"""
import collections, concurrent.futures as cf, importlib, pathlib, random, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT, LIMIT, RANDOM = T.grid.ROOT, .1, 5
S, W, LC, H = (importlib.import_module(m) for m in ("steady-swaps", "word-order", "line-code", "hidden-letters"))


def order(ws):
    """How much harder a word is to guess with the words mixed up, in bits a word."""
    r, n = random.Random(4), sum(map(len, ws)) + len(ws)
    real = W.bits(" ".join(ws))
    mixed = st.mean(W.bits(" ".join(r.sample(ws, len(ws)))) for _ in range(2))
    return (mixed - real) * n / len(ws)


def closest(ws):
    """The pair of letters nearest a coin toss, all places together: (score, one, other)."""
    c, g = collections.Counter(ws), collections.defaultdict(collections.Counter)
    for w, k in c.items():
        for i in range(len(w)):
            g[w[:i] + "_" + w[i + 1:]][w[i]] += k
    top, best = [x for x, _ in collections.Counter(x for w in ws for x in w).most_common(26)], None
    for i, a in enumerate(top):
        for b in top[i + 1:]:
            s = [(v[a], v[b]) for v in g.values() if v[a] + v[b] >= 8]
            if len(s) >= 8 and (u := S.uneven(s)) and u[1] < LIMIT and (best is None or u[1] < best[0]):
                best = (u[1], a, b)
    return best


def join(ws, a, b):
    return [w.replace(b, a) for w in ws]


def test(job):
    name, kind, ws, size = job
    n, cut = 0, []
    for w in ws:
        cut.append(w)
        n += len(w) + 1
        if n >= size:
            break
    ws, start = cut, len({x for w in cut for x in w})
    before, pairs, now = order(ws), [], ws
    while len(pairs) < start // 2 and (q := closest(now)):
        pairs.append(q[1:])
        now = join(now, *q[1:])
    after, r, luck = order(now) if pairs else before, random.Random(8), []
    for _ in range(RANDOM if pairs else 0):
        t = ws
        for _ in pairs:
            top = [x for x, _ in collections.Counter(x for w in t for x in w).most_common(18)]
            t = join(t, *r.sample(top, 2))
        luck.append(order(t))
    return name, kind, n, start, " ".join(a + b for a, b in pairs), before, after, st.mean(luck) if luck else before, max(luck) if luck else before


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    flat = lambda r: [r] if isinstance(r, str) else [w for x in r for w in flat(x)]
    X, M = importlib.import_module("more-texts"), importlib.import_module("meaning").texts()
    run, grids = X.loagaeth()
    texts = [("Liber Loagaeth, 1583", "made up by a person", flat(run) + flat(grids))]
    for c, t in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy")):
        for w, say in (("A", "first way"), ("B", "second way")):
            texts.append((f"{t}, {say}", "Voynich", [LC.voynich(x) for l in T.copy(c) if T.CUR[l["page"]] == w for x in l["w"]]))
    r = random.Random(6)
    for n, say in (("latin-macer", "Latin"), ("french-menagier", "French"), ("greek-nt", "Greek")):
        ws = flat(M[n][1])
        texts.append((say, "real language", ws))
        top = [x for x, _ in collections.Counter(x for w in ws for x in w).most_common(10)]
        for k, sure in (("two signs a letter", .5), ("two signs a letter, one used 7 times in 10", .7)):
            two = {x: x.upper() if x.upper() != x and len(x.upper()) == 1 else chr(0x2460 + i) for i, x in enumerate(top)}
            texts.append((f"{say} in a code, {k}", "in a code", ["".join(two[x] if x in two and r.random() > sure else x for x in w) for w in ws]))
    for f in [*sorted((ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt"))[:3], *sorted(pathlib.Path(sys.argv[2]).glob("*.txt"))]:
        P, _ = H.book(f, {p for p in T.DEV if T.CUR[p] == "B"})
        name = f"quimqu's fake {f.stem[-1]}" if "seed" in f.stem else f.stem
        texts.append((name, "fake" if "fake" in name else "in my code", [LC.voynich(w) for w in flat(P)]))
    texts.append(("Timm and Schinner's copying program", "fake", flat(M["self-citation (Timm and Schinner) (C2)"][1])))
    least = sum(len(w) + 1 for w in texts[0][2])
    with cf.ProcessPoolExecutor(6) as ex:
        R = list(ex.map(test, [(*t, s) for s in (40000, least) for t in texts if s == least or sum(len(w) + 1 for w in t[2]) >= s]))
    show = lambda p: " ".join("=".join(S.SAY.get(x, x) for x in q) for q in p.split())
    with open(ROOT / "meaning/merge-swaps.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/merge-swaps.py\ntext\tkind\tletters\tsigns\tjoined\tbefore\tafter\trandom\trandom_top\n")
        for n, k, size, start, p, b, a, l, m in R:
            p = show(p) if k in ("Voynich", "fake", "in my code") else " ".join("=".join(q) for q in p.split())
            f.write(f"{n}\t{k}\t{size}\t{start}\t{p}\t{b:.3f}\t{a:.3f}\t{l:.3f}\t{m:.3f}\n")
            print(n[:48].ljust(50), size, f"before {b:.2f} after {a:.2f} random {l:.2f} (top {m:.2f})", p)


if __name__ == "__main__":
    main()
