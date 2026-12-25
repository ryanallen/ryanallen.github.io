"""Once the letters that meet are allowed for, does anything else decide which word comes after which?

    python voynich/tools/pairs-left.py FOLDER     FOLDER as in texts_all.py
    python voynich/tools/pairs-left.py --self-test

Each line's own words are put in 80 new orders that keep only how often the last SIGNS letters of one word meet the first SIGNS letters of the next
(as in mixed-lines.py). The first and last word of each line stay where they are, since they have habits of their own. For every pair of the 80 commonest
words that the orders put side by side, real count against the orders' average. left: the sum of (real - average) squared over average, for the real text
divided by the same for the new orders themselves; 1 means nothing is left. above: how many spreads of the orders the real one sits over them.
same_in_halves: the likeness, -1 to 1, between what is left on odd pages and on even pages; a real habit shows up in both. least: 100 pairs of new
orders in place of the real one, the 95th highest. Control "letters only": a text that is itself one of the new orders. Development pages only.
Writes meaning/pairs-left.tsv and meaning/pairs-left-words.tsv (the Voynich pairs furthest from the average in all three copies).
"""
import collections, concurrent.futures as cf, importlib, math, pathlib, random, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = importlib.import_module("doubled-words")
ORDERS = 80


def orders(P, signs, r, keep=ORDERS):
    """New orders of each line, keeping the letters that meet and the first and last word."""
    e, s = (lambda w: w[-signs:]), (lambda w: w[:signs])
    L = [[(w, e(w), s(w)) for w in l] for p in P for l in p]
    meet = lambda M: collections.Counter((a[1], b[2]) for l in M for a, b in zip(l, l[1:]))
    real, M, W = meet(L), [[l[0], *r.sample(l[1:-1], len(l) - 2), l[-1]] for l in L], {}
    out, rnd, exp = [], r.random, math.exp

    def sweep(n):
        get = W.get
        for l in M:
            m = len(l) - 2
            if m < 2:
                continue
            for _ in range(n * m):
                i, j = 1 + int(rnd() * m), 1 + int(rnd() * m)
                if i == j:
                    continue
                at = {i - 1, i, j - 1, j}
                a = sum(get((l[k][1], l[k + 1][2]), 0) for k in at)
                l[i], l[j] = l[j], l[i]
                d = sum(get((l[k][1], l[k + 1][2]), 0) for k in at) - a
                if d < 0 and rnd() >= exp(d):
                    l[i], l[j] = l[j], l[i]
    for _ in range(14):
        sweep(3)
        now = meet(M)
        for p in set(real) | set(now):
            W[p] = W.get(p, 0) + .7 * math.log((real[p] + .5) / (now[p] + .5))
    for _ in range(keep):
        sweep(2)
        out.append([[w for w, _, _ in l] for l in M])
    return out


def table(L, ix):
    M = np.zeros((len(ix), len(ix)))
    for l in L:
        for a, b in zip(l, l[1:]):
            if a in ix and b in ix:
                M[ix[a], ix[b]] += 1
    return M


def one(job):
    name, kind, P, signs = job
    r = random.Random(1)
    P = [[l for l in p if len(l) > 3] for p in P]
    if kind == "letters only":
        X = iter(orders(P, 1, random.Random(9), 1)[0])
        P = [[next(X) for _ in p] for p in P]
    half = [i % 2 for i, p in enumerate(P) for _ in p]
    L = [l for p in P for l in p]
    ix = {w: i for i, (w, _) in enumerate(collections.Counter(w for l in L for w in l).most_common(80))}
    two = lambda X: np.array([table([l for l, h in zip(X, half) if h == k], ix) for k in (0, 1)])
    Z = np.array([two(o) for o in orders(P, signs, r)])
    R = two(L)
    E = Z.mean(0)
    ok = E.sum(0) >= 1
    f = lambda t: float((((t.sum(0) - E.sum(0)) ** 2 / (E.sum(0) + 1e-9))[ok]).sum())
    z = np.array([f(t) for t in Z])
    left = lambda t: ((t - E) / np.sqrt(E + .3))[:, ok]
    like = lambda t: float(np.corrcoef(*left(t))[0, 1])
    lk = sorted(like(np.array([Z[r.randrange(ORDERS)][0], Z[r.randrange(ORDERS)][1]])) for _ in range(100))
    O, X = R.sum(0), E.sum(0)
    names = list(ix)
    d = {(names[i], names[j]): (int(O[i, j]), float(X[i, j]), float((O[i, j] - X[i, j]) / Z.sum(1)[:, i, j].std())) for i, j in zip(*np.where(ok))} if kind == "Voynich" else {}
    return (name, kind, signs, sum(map(len, L)), int(ok.sum()), f(R) / z.mean(), (f(R) - z.mean()) / z.std(), like(R), lk[94]), d


def main():
    F, J = sys.argv[1], []
    M, S = importlib.import_module("middles"), importlib.import_module("same-company")
    V = {c: T.pages(T.copy(c)) for c in ("ZL", "IT", "RF")}
    shape = [[len(l) for l in p] for p in V["ZL"]]

    def lay(P):
        it, out = iter([w for p in P for l in p for w in l]), []
        for p in shape:
            q = [[w for _, w in zip(range(n), it)] for n in p]
            out.append([l for l in q if l])
        return [p for p in out if p]
    J += [(f"Voynich {c}", "Voynich", P) for c, P in V.items()]
    J += [(f"Voynich {c}, one of my new orders", "letters only", P) for c, P in V.items()]
    B = T.bible(F)
    for k, P in B.items():
        P = [[[x for x in (T.norm(w) for w in l) if x] for l in p] for p in P]
        if sum(len(l) for p in P for l in p) >= 20000 and k.split(", ")[1] in ("German", "Latin", "Italian", "French", "Hebrew", "Czech", "Indonesian", "Finnish", "Turkish", "Hungarian", "Vietnamese", "Arabic", "Greek", "English", "Basque", "Spanish"):
            J.append((k, "language", lay(P)))
    J.append(("Bible, German, one of my new orders", "letters only", next(x[2] for x in J if x[0] == "Bible, German")))
    J += [(f"quimqu fake {i + 1}", "fake", list(M.fake(k).values())) for i, k in enumerate(M.FAKES)]
    C = ROOT / "sources/controls"
    J += [(f"my fake {f.stem.split()[-1]}", "our fake", [p for P in S.coded(f).values() for p in P]) for f in sorted((C / "hidden/back-full").glob("full*.txt"))]
    J += [(f"{f.stem}", "coded book", [p for P in S.coded(f).values() for p in P]) for f in sorted((C / "hidden/hid2").glob("*letter*.txt")) if "jumbled" not in f.stem]
    J += [(f"naibbe {f.stem}", "coded book", lay(S.plain(f))) for f in sorted((C / "naibbe").glob("*cipher*.txt"))]
    J += [("timm-schinner", "fake", lay(S.plain(f))) for f in sorted((C / "timm-schinner").glob("*.txt"))]
    with cf.ProcessPoolExecutor(8) as ex:
        Q = list(ex.map(one, [(*j, s) for j in J for s in (1, 2)]))
    R = [q[0] for q in Q]
    head = "text\tkind\tletters_kept\twords\tpairs\tleft\tabove\tsame_in_halves\tleast\n"
    (ROOT / "meaning/pairs-left.tsv").write_text("# written by tools/pairs-left.py\n" + head + "\n".join("\t".join(f"{v:.3g}" if isinstance(v, float) else str(v) for v in x) for x in R) + "\n", encoding="utf-8", newline="\n")
    for x in R:
        print(x[0][:44].ljust(46), x[2], x[3], x[4], " ".join(f"{v:.2f}" for v in x[5:]))
    out = []
    for s in (1, 2):
        d = [q[1] for q in Q if q[0][1] == "Voynich" and q[0][2] == s]
        for p in set(d[0]) & set(d[1]) & set(d[2]):
            v = [x[p][2] for x in d]
            if min(v) > 3 or max(v) < -3:
                out.append((s, *p, *(f"{x[p][0]} / {x[p][1]:.1f}" for x in d), min(v, key=abs)))
    out.sort(key=lambda x: (x[0], -abs(x[-1])))
    (ROOT / "meaning/pairs-left-words.tsv").write_text("# written by tools/pairs-left.py\nletters_kept\tfirst\tnext\tZL\tIT\tRF\tleast_spreads\n" + "\n".join("\t".join(f"{v:.1f}" if isinstance(v, float) else str(v) for v in x) for x in out) + "\n", encoding="utf-8", newline="\n")
    print(len(out), "pairs"); [print(*x) for x in out[:45]]


def self_test():
    r = random.Random(0)
    V = [a + b + c for a in "abc" for b in "mn" for c in "xyz"]
    g = {w: r.sample(V, 6) for w in V}
    P, Q = [], []
    for _ in range(60):
        p, w = [], r.choice(V)
        for _ in range(20):
            l = [w := r.choice(g[w]) for _ in range(9)]
            p.append(l)
        P.append(p)
        Q.append([[r.choice(V) for _ in range(9)] for _ in range(20)])
    a, b = one(("", "", P, 1))[0], one(("", "", Q, 1))[0]
    c = one(("", "letters only", P, 1))[0]
    assert a[6] > 20 and a[7] > .5 and abs(b[6]) < 3 and abs(c[6]) < 3.5, (a, b, c)
    print("self-test: 4 of 4", a[5:], b[5:], c[5:])


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main()
