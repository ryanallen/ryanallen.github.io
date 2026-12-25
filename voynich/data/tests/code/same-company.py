"""Does each common word keep the same kind of neighbors all through the book, as "the" does in English?

    python voynich/tools/same-company.py FOLDER     FOLDER as in texts_all.py; fakes from sources/controls
    python voynich/tools/same-company.py --self-test

Pages are dealt at random into two halves, ten times over, and the ten scores are averaged. For every word used 8 times or more in each half (the 60 commonest), count which of the 100 commonest words
stand right before and right after it on its line. What the last SIGNS signs of a word already say about the next word is taken out: a neighbor is
expected as often as it follows any word with that ending (and the other way round for the word before). SIGNS is 0 (nothing taken out but how common the neighbor is), 1 and 2. Then each word in one half looks for itself
among the words of the other half, by the likeness of what is left. score: how many of the other words it beats, 0.5 is a guess, 1 is always itself.
mixed: the same after the words of each page are put in random order, 20 times, which keeps the subject of each page and loses the neighbors.
Development pages only. Writes meaning/same-company.tsv.
"""
import collections, concurrent.futures as cf, importlib, pathlib, random, re, statistics as st, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT = pathlib.Path(__file__).resolve().parents[1]
SIZES = (7000, 14000)


def trim(P, n):
    out, k = [], 0
    for p in P:
        if k >= n:
            break
        out.append(p)
        k += sum(len(l) for l in p)
    return out if k >= n * .85 else None


def left_over(P, words, near, signs):
    """words x (before + after) matrix of what is left once the word's edge has been allowed for."""
    W, N = {w: i for i, w in enumerate(words)}, {w: i for i, w in enumerate(near)}
    m = len(near)
    out = []
    for side in (0, 1):
        obs = np.zeros((len(words), m + 1))
        by = collections.defaultdict(lambda: np.zeros(m + 1))
        edge = (lambda w: w[max(0, len(w) - signs):] if signs else "") if side else (lambda w: w[:signs])
        for p in P:
            for l in p:
                for a, b in zip(l, l[1:]):
                    x, y = (a, b) if side else (b, a)
                    j = N.get(y, m)
                    by[edge(x)][j] += 1
                    if x in W:
                        obs[W[x], j] += 1
        E = np.array([by[edge(w)] / max(1, by[edge(w)].sum()) * obs[i].sum() for i, w in enumerate(words)])
        out.append((obs - E) / np.sqrt(E + .5))
    return np.hstack(out)


def score(P, signs):
    v = [x for x in (deal(P, signs, n) for n in range(10)) if x]
    return (st.mean(a for a, _ in v), round(st.mean(n for _, n in v))) if len(v) > 5 else None


def deal(P, signs, seed):
    P = list(P)
    random.Random(seed).shuffle(P)
    A, B = P[::2], P[1::2]
    ca, cb = (collections.Counter(w for p in H for l in p for w in l) for H in (A, B))
    both = ca + cb
    words = [w for w, _ in both.most_common() if ca[w] >= 8 and cb[w] >= 8][:60]
    if len(words) < 15:
        return None
    near = [w for w, _ in both.most_common(100)]
    a, b = left_over(A, words, near, signs), left_over(B, words, near, signs)
    a, b = (x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-9) for x in (a, b))
    s = a @ b.T
    d = np.diag(s)
    n = len(words)
    r = [((s[i] < d[i]).sum() + (s[:, i] < d[i]).sum()) / (2 * (n - 1)) for i in range(n)]
    return float(np.mean(r)), n


def mix(P, r):
    out = []
    for p in P:
        w = [x for l in p for x in l]
        r.shuffle(w)
        i, q = 0, []
        for l in p:
            q.append(w[i:i + len(l)])
            i += len(l)
        out.append(q)
    return out


def one(job):
    name, kind, P, size = job
    P = trim(P, size)
    if not P:
        return []
    out, r = [], random.Random(1)
    M = [mix(P, r) for _ in range(20)]
    for signs in (0, 1, 2):
        x = score(P, signs)
        if not x:
            continue
        z = [v[0] for v in (score(m, signs) for m in M) if v]
        out.append((name, kind, size, signs, x[1], x[0], st.mean(z), min(z), max(z), x[0] - st.mean(z)))
    return out


def coded(f):
    """A fake or coded book laid out as the Voynich is, page by page: working pages only, the two ways apart."""
    g = {"A": collections.OrderedDict(), "B": collections.OrderedDict()}
    for t in f.read_text(encoding="utf-8").splitlines():
        q = re.match(r"<([^.>]+)\.[^,>]+,[^>]*>\s*(.*)", t)
        if q and q.group(1) in T.DEV and T.CUR.get(q.group(1)) in g:
            w = [x for x in re.sub(r"<[^>]*>", "", q.group(2)).split(".") if x]
            if w:
                g[T.CUR[q.group(1)]].setdefault(q.group(1), []).append(w)
    return {k: list(v.values()) for k, v in g.items()}


def plain(f):
    L = [l.split() for l in f.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip() and l[0] not in "#<"]
    return [L[i:i + 23] for i in range(0, len(L), 23)]


def main():
    if sys.argv[1] == "--self-test":
        r = random.Random(3)
        V = [f"{a}{b}{c}" for a in "abc" for b in "defg" for c in "hij"]
        g = {w: r.sample(V, 6) for w in V}
        real, w = [], V[0]
        for _ in range(9000):
            real.append(w)
            w = r.choice(g[w])
        flat = st.mean(score(T.cut([r.choice(V) for _ in range(9000)]), 1)[0] for _ in range(20))
        kept = score(T.cut(real), 1)[0]
        print(f"kept neighbors {kept:.2f}, no neighbors {flat:.2f} (20 texts)")
        assert kept > .9 and .46 < flat < .54
        return
    F, J = sys.argv[1], []
    for c in ("ZL", "IT", "RF"):
        L = T.copy(c)
        for way in "AB":
            J.append((f"Voynich {c}, way {way}", "Voynich", T.pages([l for l in L if T.CUR.get(l["page"]) == way])))
    J += [(k, "language", v) for k, v in T.ud(F).items()] + [(k, "language", v) for k, v in T.bible(F).items()]
    J += [(k, "language", v) for k, v in T.rem(F).items()]
    C = ROOT / "sources/controls"
    for d in ("hid2", "back-full", "first2", "two-back"):
        for f in sorted((C / "hidden" / d).glob("*.txt")):
            k = "coded book" if "letter" in f.stem and "jumbled" not in f.stem else "our fake"
            J += [(f"{d} {f.stem}, way {w}", k, P) for w, P in coded(f).items()]
    M = importlib.import_module("middles")
    J += [(f"quimqu fake {i + 1}", "fake", list(M.fake(k).values())) for i, k in enumerate(M.FAKES)]
    for d in ("timm-schinner", "naibbe"):
        J += [(f"{d} {f.stem}", "coded book" if d == "naibbe" and "cipher" in f.stem else "language" if d == "naibbe" else "fake", plain(f)) for f in sorted((C / d).glob("*.txt"))]
    jobs = [(*j, s) for j in J for s in SIZES if j[2]]
    with cf.ProcessPoolExecutor(8) as ex:
        R = [x for v in ex.map(one, jobs) for x in v]
    (ROOT / "meaning/same-company.tsv").write_text("# written by tools/same-company.py\ntext\tkind\twords_used\tsigns_allowed_for\twords_scored\tscore\tmixed\tmixed_low\tmixed_high\tabove_mixed\n" + "\n".join("\t".join(f"{v:.4g}" if isinstance(v, float) else str(v) for v in x) for x in R) + "\n", encoding="utf-8")
    for x in R:
        if x[1] != "language" and x[3] == 2 or x[1] == "Voynich":
            print(x[0][:44].ljust(46), x[2], x[3], x[4], " ".join(f"{v:.3f}" for v in x[5:]))
    for s in SIZES:
        for g in (0, 1, 2):
            v = sorted((x[9], x[5], x[0]) for x in R if x[1] == "language" and x[2] == s and x[3] == g)
            print(s, g, len(v), "languages: above mixed, lowest", [(round(a, 3), n[:22]) for a, _, n in v[:4]], "middle", round(st.median(a for a, *_ in v), 3), "highest", round(v[-1][0], 3))


if __name__ == "__main__":
    main()
