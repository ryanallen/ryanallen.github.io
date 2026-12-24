"""The sorter of parts-sort.py for a code with three parts to a word: a letter in the start, one in the middle and one in the end.

    python voynich/tools/parts-sort3.py FOLDER      FOLDER as in texts_all.py; our own fakes from sources/controls/hidden/hid2

Every word of three signs or more is cut once into a start, a middle and an end (part-codes.py), from the text alone; shorter words are left out.
What the last sign before a part explains is taken out, and what is left over sorts the starts, the middles and the ends into GROUPS groups each: a
start by the middles after it and the ends before it, a middle by the starts before it and the ends after it, an end by the middles before it and the
starts of the next word. order: on pages kept back, how much the group of the end of a word helps guess the start of the next, in bits, less the same
after words trade places on their page (6 times over), as in parts-sort.py. Hidden books: Latin, Italian and German Bibles three letters to a word,
10 and 20 choices for a letter, as written and with the letters jumbled first. found: the share of what the letters could tell that the groups
tell, less the same with the parts dealt into groups at random. Writes meaning/parts-sort3.tsv.
"""
import collections, concurrent.futures as cf, importlib, pathlib, random, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
PS, SC = importlib.import_module("parts-sort"), importlib.import_module("parts-sort-scribes")
Q, H, T = PS.Q, PS.H, SC.T
K, TRADES, LANGS, WORDS = PS.GROUPS, 6, ("Latin", "Italian", "German"), 6000


def cutter(P):
    words = collections.Counter(w for page in P for l in page for w in l if len(w) >= 3)
    c = Q.cut3(words)
    split = lambda w: [(i, j) for i in range(1, len(w) - 1) for j in range(i + 1, len(w))]
    at = {w: max(split(w), key=lambda q: c[0][w[:q[0]]] * c[1][w[q[0]:q[1]]] * c[2][w[q[1]:]]) for w in words}
    return lambda P: [[[(w[:at[w][0]], w[at[w][0]:at[w][1]], w[at[w][1]:]) if len(w) >= 3 else None for w in l] for l in page if l] for page in P]


def tables(pages, ids):
    n = [len(i) + 1 for i in ids]
    A, B, N = np.zeros((n[0], n[1])), np.zeros((n[1], n[2])), np.zeros((n[2], n[0]))
    num = lambda w: [ids[k].get(w[k], 0) for k in range(3)]
    for page in pages:
        for l in page:
            for w in l:
                if w:
                    s, m, e = num(w)
                    A[s, m] += 1
                    B[m, e] += 1
            for a, b in zip(l, l[1:]):
                if a and b:
                    N[num(a)[2], num(b)[0]] += 1
    return A, B, N


def sort(A, B, N, last, k):
    E = [PS.expected(X, last[i])[0] for i, X in enumerate((A, B, N))]
    R = [PS.left(X, e) for X, e in zip((A, B, N), E)]
    w = [A.sum(1) + N.sum(0) + 1, A.sum(0) + B.sum(1) + 1, B.sum(0) + N.sum(1) + 1]

    def first(X, w):
        U, S, _ = np.linalg.svd(X / np.sqrt(w)[:, None], full_matrices=False)
        return PS.best(U[:, :k] * S[:k], k, w)
    g = [first(np.hstack([R[0], R[2].T]), w[0]), first(np.hstack([R[0].T, R[1]]), w[1]), first(np.hstack([R[1].T, R[2]]), w[2])]
    hot = lambda g: np.eye(k)[g]
    for _ in range(PS.ROUNDS):
        g[0] = PS.best(np.hstack([PS.left(A @ hot(g[1]), E[0] @ hot(g[1])), PS.left(N.T @ hot(g[2]), E[2].T @ hot(g[2]))]) / np.sqrt(w[0])[:, None], k, w[0])
        g[1] = PS.best(np.hstack([PS.left(A.T @ hot(g[0]), E[0].T @ hot(g[0])), PS.left(B @ hot(g[2]), E[1] @ hot(g[2]))]) / np.sqrt(w[1])[:, None], k, w[1])
        g[2] = PS.best(np.hstack([PS.left(B.T @ hot(g[1]), E[1].T @ hot(g[1])), PS.left(N @ hot(g[0]), E[2] @ hot(g[0]))]) / np.sqrt(w[2])[:, None], k, w[2])
    return g


def named(pages, least):
    seen = [collections.Counter(w[k] for page in pages for l in page for w in l if w) for k in range(3)]
    ids = [{x: i + 1 for i, x in enumerate(sorted(x for x, c in s.items() if c >= least))} for s in seen]
    return ids, [["?"] + [x[-1] for x in i] for i in ids]


def across(pages):
    out = []
    for fold in range(5):
        tr = [page for p, page in enumerate(pages) if p % 5 != fold]
        ids, last = named(tr, 3)
        A, B, N = tables(tr, ids)
        g = sort(A, B, N, last, K)
        pairs = [(ids[2].get(a[2], 0), ids[0].get(b[0], 0)) for p, page in enumerate(pages) if p % 5 == fold for l in page for a, b in zip(l, l[1:]) if a and b]
        out.append(PS.gain(N, last[2], g[2], g[0], K, pairs) / max(1, len(pairs)))
    return np.mean(out)


def one(job):
    kind, name, P, key = job
    P = Q.tuned(Q.kit(P[0], 3), *P[1:], True) if key else P
    cut = cutter(P)
    real = across(cut(P))
    traded = np.mean([across(cut(PS.traded(P, s))) for s in range(TRADES)])
    found = ""
    if key:
        pages = cut(P)
        flat = [x for page in pages for l in page for w in l for x in enumerate(w)]
        assert len(flat) == len(key), (name, len(flat), len(key))
        ids, last = named(pages, 1)
        g = sort(*tables(pages, ids), last, K)
        tell = lambda g: H.told([1000 * k + int(g[k][ids[k][x]]) for k, x in flat], key)
        r = np.random.default_rng(1)
        found = f"{tell(g) - np.mean([tell([r.permutation(q) for q in g]) for _ in range(5)]):.3f}"
    return kind, name, f"{real:.4f}", f"{traded:.4f}", f"{real - traded:.4f}", found


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    books = {"Voynich": SC.voynich("ZL"), "Voynich, second typed copy": SC.voynich("IT")}
    for f in sorted((grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt")):
        books["quimqu's fake " + f.stem[-1]] = SC.named(f)
    for f in sorted((grid.ROOT / "sources/controls/hidden/hid2").glob("my fake ?.txt")):
        books[f.stem] = SC.named(f)
    T.cut.__defaults__ = (60000,)
    B = {k: [c for page in T.bible(sys.argv[1])["Bible, " + k] for l in page for w in l for c in re.sub(r"[\W\d_]", "", w)][:3 * WORDS] for k in LANGS}
    jobs = []
    for way, said in (("A", "first way"), ("B", "second way")):
        jobs += [("Voynich" if n.startswith("Voynich") else "fake, says nothing", f"{n}, {said}", [g[p] for p in g if p in T.DEV and T.CUR[p] == way], None) for n, g in books.items()]
        V = [g for p, g in books["Voynich"].items() if p in T.DEV and T.CUR[p] == way]
        for lang, s in B.items():
            for n in (10, 20):
                for jumbled in (False, True):
                    t = s[:]
                    if jumbled:
                        random.Random(5).shuffle(t)
                    jobs.append((f"hidden {lang}, jumbled" if jumbled else f"hidden {lang}", f"{lang}, {n} choices, {said}", (V, [t[i:i + 3] for i in range(0, len(t), 3)], n, 1), t))
    rows = [("kind", "text", "across", "across_traded", "order", "found")]
    with cf.ProcessPoolExecutor(12) as ex:
        for q in ex.map(one, jobs):
            rows.append(q)
            print(*q, sep="\t", flush=True)
    (grid.ROOT / "meaning/parts-sort3.tsv").write_text("# written by tools/parts-sort3.py\n" + "\n".join("\t".join(q) for q in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
