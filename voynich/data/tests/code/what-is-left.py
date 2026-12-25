"""What is the little that still ties neighboring words once the letters that meet are allowed for?

    python voynich/tools/what-is-left.py FOLDER     FOLDER as in texts_all.py
    python voynich/tools/what-is-left.py --self-test

As pairs-left.py, with more kept in the new orders, one rule at a time and then together:
meet: last letter against next first letter. two: last two letters against next first two. length: how long a word is against how long the next one is. place: which first and last letters stand in the
first, middle or last third of the line. start: first letter against next first letter. end: last letter against next last letter. alike: whether the two
words are the same, one letter apart, or neither. score: 1 means the real order looks like the new ones. same_in_halves as in pairs-left.py.
Development pages only. Writes meaning/what-is-left.tsv.
"""
import collections, concurrent.futures as cf, functools, importlib, math, pathlib, random, sys, warnings
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT = pathlib.Path(__file__).resolve().parents[1]
Q = importlib.import_module("pairs-left")
ORDERS = 60


@functools.lru_cache(None)
def off(a, b):
    if a == b:
        return 0
    if abs(len(a) - len(b)) > 1:
        return 2
    if len(a) == len(b):
        return min(2, sum(x != y for x, y in zip(a, b)))
    if len(a) > len(b):
        a, b = b, a
    return 1 if any(b[:i] + b[i + 1:] == a for i in range(len(b))) else 2


PAIR = {"meet": lambda a, b: (a[-1], b[0]), "two": lambda a, b: (a[-2:], b[:2]), "length": lambda a, b: (min(len(a), 9), min(len(b), 9)), "start": lambda a, b: (a[0], b[0]),
        "end": lambda a, b: (a[-1], b[-1]), "alike": off}
SETS = [("meet",), ("meet", "length"), ("meet", "place"), ("meet", "start"), ("meet", "end"), ("meet", "alike"), ("meet", "length", "place", "start", "end", "alike"), ("meet", "two"), ("meet", "two", "length", "place", "start", "end", "alike")]


def orders(L, rules, r, keep=ORDERS):
    W, rnd, exp = {}, r.random, math.exp
    pr, place = [(k, PAIR[k]) for k in rules if k != "place"], "place" in rules
    keys = functools.lru_cache(None)(lambda a, b: tuple((k, f(a, b)) for k, f in pr))

    def spot(w, i, n):
        t = 3 * i // n
        return (("s", w[0], t), ("e", w[-1], t)) if place else ()

    def count(M):
        c = collections.Counter()
        for l in M:
            for a, b in zip(l, l[1:]):
                c.update(keys(a, b))
            for i, w in enumerate(l):
                c.update(spot(w, i, len(l)))
        return c
    real, M, val = count(L), [[l[0], *r.sample(l[1:-1], len(l) - 2), l[-1]] for l in L], {}

    def v(a, b):
        x = val.get((a, b))
        if x is None:
            x = val[a, b] = sum(W.get(k, 0) for k in keys(a, b))
        return x

    def sweep(n):
        for l in M:
            m, size = len(l) - 2, len(l)
            if m < 2:
                continue
            for _ in range(n * m):
                i, j = 1 + int(rnd() * m), 1 + int(rnd() * m)
                if i == j:
                    continue
                at = {i - 1, i, j - 1, j}
                a = sum(v(l[k], l[k + 1]) for k in at)
                if place and 3 * i // size != 3 * j // size:
                    a += sum(W.get(k, 0) for x in (i, j) for k in spot(l[x], x, size)) - sum(W.get(k, 0) for x, y in ((i, j), (j, i)) for k in spot(l[x], y, size))
                l[i], l[j] = l[j], l[i]
                d = sum(v(l[k], l[k + 1]) for k in at) - a
                if d < 0 and rnd() >= exp(d):
                    l[i], l[j] = l[j], l[i]
    for _ in range(16):
        sweep(3)
        now = count(M)
        for k in set(real) | set(now):
            W[k] = W.get(k, 0) + .6 / max(1, len(pr)) ** .5 * math.log((real[k] + .5) / (now[k] + .5))
        val.clear()
    out = []
    for _ in range(keep):
        sweep(2)
        out.append([list(l) for l in M])
    return out


def one(job):
    warnings.filterwarnings("ignore")
    name, kind, P, rules = job
    r = random.Random(1)
    P = [[l for l in p if len(l) > 3] for p in P]
    half, L = [i % 2 for i, p in enumerate(P) for _ in p], [l for p in P for l in p]
    ix = {w: i for i, (w, _) in enumerate(collections.Counter(w for l in L for w in l).most_common(80))}
    two = lambda X: np.array([Q.table([l for l, h in zip(X, half) if h == k], ix) for k in (0, 1)])
    Z, R = np.array([two(o) for o in orders(L, rules, r)]), two(L)
    E = Z.mean(0)
    ok = E.sum(0) >= 1
    f = lambda t: float((((t.sum(0) - E.sum(0)) ** 2 / (E.sum(0) + 1e-9))[ok]).sum())
    z = np.array([f(t) for t in Z])
    left = ((R - E) / np.sqrt(E + .3))[:, ok]
    return name, kind, " + ".join(rules), int(ok.sum()), float(f(R) / z.mean()), float((f(R) - z.mean()) / z.std()), float(np.corrcoef(*left)[0, 1])


def main():
    F, J = sys.argv[1], []
    M, S = importlib.import_module("middles"), importlib.import_module("same-company")
    V = {c: T.pages(T.copy(c)) for c in ("ZL", "IT", "RF")}
    shape = [[len(l) for l in p] for p in V["ZL"]]

    def lay(P):
        it, out = iter([w for p in P for l in p for w in l]), []
        for p in shape:
            out.append([l for l in ([w for _, w in zip(range(n), it)] for n in p) if l])
        return [p for p in out if p]
    J += [(f"Voynich {c}", "Voynich", P) for c, P in V.items()]
    B = T.bible(F)
    J += [(k, "language", lay([[[x for x in (T.norm(w) for w in l) if x] for l in p] for p in B[k]])) for k in ("Bible, German", "Bible, Latin", "Bible, Vietnamese")]
    J += [(f"quimqu fake {i + 1}", "fake", list(M.fake(k).values())) for i, k in enumerate(M.FAKES)]
    C = ROOT / "sources/controls"
    J += [(f"my fake {f.stem.split()[-1]}", "our fake", [p for P in S.coded(f).values() for p in P]) for f in sorted((C / "hidden/back-full").glob("full*.txt"))]
    J += [(f.stem, "coded book", [p for P in S.coded(f).values() for p in P]) for f in sorted((C / "hidden/hid2").glob("*letter*.txt")) if "jumbled" not in f.stem]
    J += [("Naibbe", "coded book", lay(S.plain(C / "naibbe/nathist_output_ciphertext.txt")))]
    J += [("Timm and Schinner's", "fake", lay(S.plain(f))) for f in sorted((C / "timm-schinner").glob("*.txt"))]
    with cf.ProcessPoolExecutor(8) as ex:
        R = list(ex.map(one, [(*j, s) for j in J for s in SETS]))
    (ROOT / "meaning/what-is-left.tsv").write_text("# written by tools/what-is-left.py\ntext\tkind\tkept\tpairs\tscore\tabove\tsame_in_halves\n" + "\n".join("\t".join(f"{v:.3g}" if isinstance(v, float) else str(v) for v in x) for x in R) + "\n", encoding="utf-8", newline="\n")
    print(" " * 24, *["+".join(s[1:]) if len(s) < 4 else f"all {len(s)}" for s in SETS])
    for j in J:
        print(j[0].ljust(24), " ".join(f"{x[4]:.2f}/{x[6]:.2f}" for x in R if x[0] == j[0]))


def self_test():
    r = random.Random(0)
    V = [a + b * n + c for a in "ab" for b in "m" for n in range(1, 6) for c in "xy"]
    P = []
    for _ in range(60):
        p = []
        for _ in range(20):
            l = [r.choice(V)]
            while len(l) < 9:
                w = r.choice(V)
                if (len(w) > 4) == (len(l[-1]) > 4) or r.random() < .3:
                    l.append(w)
            p.append(l)
        P.append(p)
    a, b = one(("", "", P, ("meet",))), one(("", "", P, ("meet", "length")))
    assert a[5] > 10 and abs(b[5]) < 3, (a, b)
    print("self-test: 2 of 2", a[3:], b[3:])


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main()
