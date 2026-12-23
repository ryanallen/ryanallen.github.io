"""The Voynich beside quimqu's skribe, a program that writes a whole Voynich from rules with no meaning in it
(sources/controls/quimqu-skribe/repo, github.com/quimqu/voynich-scribe, MIT and CC BY). Development pages only. The real text is
quimqu's own copy of ZL, cleaned the same way as the five fakes, so both are read alike.

    python voynich/tools/best-fake.py FOLDER TEST     FOLDER as in texts_all.py; TEST: rules phrases pairs which

rules    line break, q, added first letters, q partners on the same pages, neighbors that match in the middle
phrases  threes of words that come back
pairs    do the same two words keep sharing a line in both halves of the book (Zhang and Sheng 2026, section 5.1), beside real texts
which    the pairs that do it most, in the Voynich
Writes meaning/best-fake-TEST.tsv.
"""
import collections, concurrent.futures as cf, importlib, math, pathlib, random, re, statistics as st, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid, texts_all as T
I = importlib.import_module("ideas-thirteen")
OUT = grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out"
F = sys.argv[1]


def read(name):
    """Pages of lines; each line keeps whether it opens a paragraph."""
    g, starts = collections.OrderedDict(), {}
    for t in (OUT / f"{name}.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"<([^.>]+)\.([^,>]+),[^>]*>\s*(.*)", t)
        if m and m.group(1) in T.DEV:
            w = [x for x in re.sub(r"<[^>]*>", ".", m.group(3)).replace("{", "").replace("}", "").strip().split(".") if x]
            if w:
                g.setdefault(m.group(1), []).append(w)
                starts.setdefault(m.group(1), []).append("<%>" in m.group(3))
    return list(g.values()), list(starts.values())


NAMES = ["real"] + [f"scribe_seed{i}" for i in range(1, 6)]


def across(P, n=40):
    """Joining rule inside lines and over the line break, in bits less chance."""
    r = random.Random(1)
    return [I.J.tie([(a[-1], b[0]) for a, b in I.adjacent(P)], r), I.J.tie([(a[-1][-1], b[0][0]) for p in P for a, b in zip(p, p[1:])], r)]


def rules_one(name):
    P, S = read(name)
    a = across(P)
    q = I.held(P, "two back")
    who = collections.Counter(w for p in P for l in p for w in l[1:])
    first = [l[0] for p, s in zip(P, S) for l, k in zip(p, s) if not k and len(l) > 3 and len(l[0]) > 3]
    third = [l[2] for p, s in zip(P, S) for l, k in zip(p, s) if not k and len(l) > 3 and len(l[2]) > 3]
    f = sum(not who[w] and who[w[1:]] >= 2 for w in first) / len(first)
    t = sum(who[w] == 1 and who[w[1:]] >= 2 for w in third) / len(third)
    pq = I.partner(P, "q")
    left, x, m, hi = I.left_one(P)
    out = dict(joining=a[0], over_the_line=a[1], q_two_back=q[1], added_first=f, third_word=t, q_partner=st.mean(pq), middle_left=left, middle_chance_high=hi - m)
    for c in ("e", "[ktpf]", "o", "d", "i", "ch|sh"):
        n = lambda w: len(re.findall(c, w))
        g = lambda Q: I.W.cor([(n(u), n(v)) for u, v in I.adjacent(Q) if I.off(u, v) > 1])
        x, m, hi = I.over(g, P, 40, key=lambda w: (w[0], w[-1]))
        out["same_" + c] = x - m
        out["same_" + c + "_chance_high"] = hi - m
    return out


def phrase(P, k, n=200, key=lambda w: (w[0], w[-1]), gap=0):
    def f(Q):
        c = collections.defaultdict(list)
        for i, p in enumerate(Q):
            for l in p:
                for j in range(len(l) - k + 1):
                    c[tuple(l[j:j + k])].append(i)
        return sum(len(v) for v in c.values() if len(v) > 1 and max(v) - min(v) >= gap)
    return I.over(f, P, n, key)


def phrases_one(name):
    P, _ = read(name)
    out = {}
    for k, gap in ((2, 0), (3, 0), (3, 1), (3, 10)):
        x, m, hi = phrase(P, k, 100, gap=gap)
        out.update({f"{k}_words_{gap}_pages_apart": x, f"{k}_{gap}_chance": m, f"{k}_{gap}_highest": hi})
    return out


def near(a, b):
    """The same, one letter off, or the same once one letter is taken from each."""
    if abs(len(a) - len(b)) > 1:
        return False
    A, B = {a[:i] + a[i + 1:] for i in range(len(a))} | {a}, {b[:i] + b[i + 1:] for i in range(len(b))} | {b}
    return bool(A & B)


def replication(P, top=300, shuffles=20, seed=1, full=False):
    c = collections.Counter(w for p in P for l in p for w in l)
    V = [w for w, _ in c.most_common(top)]
    ix = {w: i for i, w in enumerate(V)}
    r = random.Random(seed)

    def count(pages):
        L = [sorted({ix[w] for w in l if w in ix}) for p in pages for l in p]
        M = np.zeros((len(L), len(V)), dtype=np.float32)
        for i, l in enumerate(L):
            M[i, l] = 1
        return M.T @ M

    def shuf(p):
        ws = [w for l in p for w in l[1:-1]]
        r.shuffle(ws)
        it = iter(ws)
        return [[l[0]] + [next(it) for _ in l[1:-1]] + ([l[-1]] if len(l) > 1 else []) for l in p]
    H = [[p for i, p in enumerate(P) if (i // 10) % 2 == h] for h in (0, 1)]
    keep = np.array([[i < j and not near(a, b) for j, b in enumerate(V)] for i, a in enumerate(V)])
    Z, E, O = [], [], []
    for h in H:
        o = count(h)
        e = sum(count([shuf(p) for p in h]) for _ in range(shuffles)) / shuffles
        Z.append((o - e) / np.sqrt(e + .5)); E.append(e); O.append(o)
    ok = keep & (E[0] >= 1) & (E[1] >= 1)
    a, b = np.nonzero(ok)
    res = []
    for z in Z:
        y = z[a, b].astype(float)
        X = np.zeros((len(y), len(V)))
        X[np.arange(len(y)), a] = 1
        X[np.arange(len(y)), b] += 1
        res.append(y - X @ np.linalg.lstsq(X, y, rcond=None)[0])
    rk = [np.argsort(np.argsort(x)) for x in res]
    rho = float(np.corrcoef(*rk)[0, 1])
    if full:
        return rho, [(V[i], V[j], O[0][i, j], E[0][i, j], O[1][i, j], E[1][i, j], x, y) for i, j, x, y in zip(a, b, *res)]
    return rho, len(a)


def layout(words, shape):
    it, out = iter(words), []
    for p in shape:
        q = []
        for n in p:
            l = [w for _, w in zip(range(n), it)]
            if len(l) < n:
                return out
            q.append(l)
        out.append(q)
    return out


def rep_job(job):
    name, P = job
    v = [replication(P, seed=s) for s in (1, 2, 3)]
    return name, st.mean(x[0] for x in v), v[0][1], sum(len(l) for p in P for l in p)


def save(test, rows):
    k = list(rows[0])
    (grid.ROOT / f"meaning/best-fake-{test}.tsv").write_text(f"# written by tools/best-fake.py {test}\n" + "\n".join("\t".join(str(r[c]) if not isinstance(r[c], float) else f"{r[c]:.4g}" for c in k) for r in [dict(zip(k, k))] + rows) + "\n", encoding="utf-8")


def compare(test, f):
    with cf.ProcessPoolExecutor(6) as ex:
        R = dict(zip(NAMES, ex.map(f, NAMES)))
    rows = []
    for k in R["real"]:
        v = [R[n][k] for n in NAMES[1:]]
        rows.append({"measure": k, "voynich": R["real"][k], "fake_mean": st.mean(v), "fake_lowest": min(v), "fake_highest": max(v), "outside": "yes" if not min(v) <= R["real"][k] <= max(v) else ""})
        print(k.ljust(28), f"{R['real'][k]:9.4g} | fakes {st.mean(v):9.4g} ({min(v):.4g} to {max(v):.4g})", "OUTSIDE" if rows[-1]["outside"] else "")
    save(test, rows)


def rules():
    compare("rules", rules_one)


def phrases():
    compare("phrases", phrases_one)


def pairs():
    real, _ = read("real")
    shape = [[len(l) for l in p] for p in real]
    jobs = [("Voynich, " + n, read(n)[0]) for n in NAMES] + [("Voynich, " + n, T.pages(T.copy(n))) for n in ("ZL", "IT", "RF")]
    r = random.Random(5)
    jobs += [("Voynich, words mixed inside pages %d" % i, [I.shuffle_page(p, r) for p in real]) for i in range(3)]
    for k, P in I.real_texts().items():
        q = layout([w for p in P for l in p for w in l], shape)
        if sum(len(l) for p in q for l in p) > 20000:
            jobs.append((k, q))
    for k, (kind, p) in importlib.import_module("meaning").texts().items():
        if kind == "method":
            q = layout([w for x in p for l in x for w in l], shape)
            if sum(len(l) for x in q for l in x) > 9000:
                jobs.append(("made: " + k, q))
    with cf.ProcessPoolExecutor(12) as ex:
        R = sorted(ex.map(rep_job, jobs), key=lambda t: -t[1])
    save("pairs", [dict(text=n, replication=x, pairs=k, words=w) for n, x, k, w in R])
    for n, x, k, w in R:
        if n.startswith(("Voynich", "made")):
            print(n.ljust(60), f"{x:+.3f}", k, "pairs", w, "words")
    q = [(x, n) for n, x, _, _ in R if not n.startswith(("Voynich", "made"))]
    print(len(q), "real texts: middle", round(st.median(x for x, _ in q), 3), "| lowest", "; ".join(f"{n} {x:.3f}" for x, n in sorted(q)[:10]))


def which():
    for src, P in (("ZL", T.pages(T.copy("ZL"))), ("fake", read("scribe_seed1")[0])):
        rho, R = replication(P, shuffles=100, full=True)
        R.sort(key=lambda t: -min(t[6], t[7]))
        print(src, f"{rho:+.3f}")
        for t in R[:25]:
            print("  ", t[0], t[1], "| first half %d where %.1f expected | second half %d where %.1f" % tuple(t[2:6]))
        if src == "ZL":
            save("which", [dict(zip("a b seen1 expected1 seen2 expected2 excess1 excess2".split(), [x if isinstance(x, str) else float(x) for x in t])) for t in R[:200]])


if __name__ == "__main__":
    globals()[sys.argv[2]]()
