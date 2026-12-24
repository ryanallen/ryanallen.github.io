"""Break the code that builds each word from two parts, by which parts stand beside which. No language is assumed.

    python voynich/tools/parts-sort.py FOLDER [FAKES]      FOLDER as in texts_all.py; FAKES: a folder with our own fakes, "my fake 1.txt" and on

The code is the one in part-codes.py: a letter in the start of each word and another in its end, several starts and ends for each letter, the writer
fitting each part to the sign before it. Letters follow each other in a language's own way, so two starts that hide the same letter are followed by
the same ends, and come after the same ends of the word before. Every word is cut once into a start and an end, from the text alone (hidden-parts.py).
What the writer's fitting explains is taken out first: a part is expected after another as often as it comes after that part's last sign. What is left
over sorts the starts into GROUPS groups and the ends into GROUPS groups (a first sort from the largest directions of the leftovers, then rounds
that sort the starts by the groups of the ends beside them and the ends by the groups of the starts).

score: on pages kept back (every fifth page, five times over), how much the group of the part before helps guess a part, in bits a part, over
knowing the last sign before it. inside: the same for ends after the start of their own word. across: for starts after the end of the word before. across_traded: across, after
words trade places with words on their own page that start and end with the same signs and stand in the same part of a line (three times over): what
a page keeping its own words gives. order: across less across_traded, what the order of the words adds. A code with a message should score above the same code with its letters jumbled first, which has every habit and
says nothing. found: for hidden messages, the share of what the letters could tell that the groups tell, less the same with the parts dealt into
groups of the same sizes at random. Writes meaning/parts-sort.tsv.
"""
import collections, concurrent.futures as cf, importlib, pathlib, random, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
Q, H, HP = importlib.import_module("part-codes"), importlib.import_module("hidden-letters"), importlib.import_module("hidden-parts")
F = Q.F
LANGS, WORDS, GROUPS, ROUNDS = ("Latin", "Italian", "German"), 9000, 24, 3


def kmeans(X, k, seed, w, rounds=30):
    r, k = np.random.default_rng(seed), min(k, len(X))  # fewer parts than groups: a group each
    C = X[r.choice(len(X), k, replace=False, p=w / w.sum())].copy()
    for _ in range(rounds):
        g = ((X ** 2).sum(1)[:, None] - 2 * X @ C.T + (C ** 2).sum(1)[None]).argmin(1)
        for j in range(k):
            if (g == j).any():
                C[j] = np.average(X[g == j], 0, weights=w[g == j])
    return g, (w * ((X - C[g]) ** 2).sum(1)).sum()


def best(X, k, w):
    return min((kmeans(X, k, s, w) for s in range(8)), key=lambda q: q[1])[0]


def counts(lines, ids):
    """Two tables of pairs. Inside a word: start, then end. Across a space: end, then the next word's start. Rows are the part that comes first."""
    ns, ne = len(ids["start"]) + 1, len(ids["end"]) + 1  # part 0 is every rare part
    M, N = np.zeros((ns, ne)), np.zeros((ne, ns))
    for l in lines:
        for a, b in zip(l, l[1:]):
            if (a[0], b[0]) == ("start", "end"):
                M[ids["start"].get(a, 0), ids["end"].get(b, 0)] += 1
            elif (a[0], b[0]) == ("end", "start"):
                N[ids["end"].get(a, 0), ids["start"].get(b, 0)] += 1
    return M, N


def expected(T, last):
    """What the fitting alone gives: each row's total, shared out as the parts come after that row's last sign. Also those shares, sign by part."""
    signs = sorted(set(last))
    S = np.zeros((len(last), len(signs)))  # rows by sign
    at = {s: i for i, s in enumerate(signs)}
    S[np.arange(len(last)), [at[x] for x in last]] = 1
    by = S.T @ T                                                    # sign by the part that follows
    share = (by + 2 * T.sum(0) / T.sum()) / (by.sum(1, keepdims=True) + 2)
    return T.sum(1, keepdims=True) * (S @ share), S, share


def left(T, E):
    return (T - E) / np.sqrt(E + .5)


def sort(M, N, lastS, lastE, k, seed=0):
    """Groups for the starts and for the ends."""
    Em, En = expected(M, lastS)[0], expected(N, lastE)[0]
    Rm, Rn = left(M, Em), left(N, En)
    ws, we = M.sum(1) + N.sum(0) + 1, M.sum(0) + N.sum(1) + 1

    def first(X, w):
        U, S, _ = np.linalg.svd(X / np.sqrt(w)[:, None], full_matrices=False)
        return best(U[:, :k] * S[:k], k, w)
    gs, ge = first(np.hstack([Rm, Rn.T]), ws), first(np.hstack([Rm.T, Rn]), we)
    hot = lambda g: np.eye(k)[g]
    for _ in range(ROUNDS):
        A, B = hot(gs), hot(ge)
        gs = best(np.hstack([left(M @ B, Em @ B), left(N.T @ B, En.T @ B)]) / np.sqrt(ws)[:, None], k, ws)
        A = hot(gs)
        ge = best(np.hstack([left(M.T @ A, Em.T @ A), left(N @ A, En @ A)]) / np.sqrt(we)[:, None], k, we)
    return gs, ge


def gain(T, last, ga, gb, k, pairs):
    """Bits the groups add on the pairs kept back, over the last sign alone. T: the learning pages' table, rows the part that comes first."""
    E, S, share = expected(T, last)
    A, B = np.eye(k)[ga], np.eye(k)[gb]
    G = (A.T @ T @ B + 5) / (A.T @ E @ B + 5)
    Z = (S @ (share @ B)) * G[ga]                    # for each first part: its last sign's odds of each group, times what the groups add
    Z = Z.sum(1)
    return sum(np.log2(G[ga[a], gb[b]] / Z[a]) for a, b in pairs)


def traded(P, seed=7):
    """The same pages with their words traded: a word only changes places with a word on its page that starts and ends with the same signs and
    stands in the same part of a line (first, last or between). Every page keeps its words and every join its signs; the order beyond that is lost."""
    r, P = random.Random(seed), [[list(l) for l in page] for page in P]
    same = collections.defaultdict(list)
    for p, page in enumerate(P):
        for i, l in enumerate(page):
            for j, w in enumerate(l):
                same[p, w[0], w[-1], 0 if j == 0 else 2 if j == len(l) - 1 else 1].append((i, j))
    for (p, *_), spots in same.items():
        ws = [P[p][i][j] for i, j in spots]
        r.shuffle(ws)
        for (i, j), w in zip(spots, ws):
            P[p][i][j] = w
    return P


def scores(lines):
    score = []
    for fold in range(5):
        seen = collections.Counter(x for p, l in lines if p % 5 != fold for x in l)
        ids = {s: {x: i + 1 for i, x in enumerate(sorted(x for x, c in seen.items() if c >= 3 and x[0] == s))} for s in ("start", "end")}
        last = {s: ["?"] + [x[1][-1] for x in ids[s]] for s in ids}  # part 0 is every rare part
        M, N = counts([l for p, l in lines if p % 5 != fold], ids)
        gs, ge = sort(M, N, last["start"], last["end"], GROUPS)
        test = [l for p, l in lines if p % 5 == fold]
        m = [(ids["start"].get(a, 0), ids["end"].get(b, 0)) for l in test for a, b in zip(l, l[1:]) if (a[0], b[0]) == ("start", "end")]
        n = [(ids["end"].get(a, 0), ids["start"].get(b, 0)) for l in test for a, b in zip(l, l[1:]) if (a[0], b[0]) == ("end", "start")]
        a, b = gain(M, last["start"], gs, ge, GROUPS, m), gain(N, last["end"], ge, gs, GROUPS, n)
        score.append(((a + b) / (len(m) + len(n)), a / len(m), b / len(n)))
    return np.array(score)


def one(job):
    kind, name, P, key = job
    words = collections.Counter(w for page in P for l in page for w in l if len(w) > 1)
    a, b = Q.cut(words)  # one cut for each word, as in hidden-parts.py, and the same in the traded pages
    at = {w: max(range(1, len(w)), key=lambda i: a[w[:i]] * b[w[i:]]) for w in words}
    parts = lambda P: [(p, [x for w in l for x in ((("start", w[:at[w]]), ("end", w[at[w]:])) if len(w) > 1 else (("whole", w),))]) for p, page in enumerate(P) for l in page if l]
    lines = parts(P)
    score = scores(lines)
    mixed = np.mean([scores(parts(traded(P, s)))[:, 2].mean() for s in (7, 8, 9)])
    found = ""
    if key:
        flat = [x for _, l in lines for x in l]
        assert len(flat) == len(key), (name, len(flat), len(key))
        ids = {s: {x: i + 1 for i, x in enumerate(sorted({x for x in flat if x[0] == s}))} for s in ("start", "end")}
        last = {s: ["?"] + [x[1][-1] for x in ids[s]] for s in ids}
        M, N = counts([l for _, l in lines], ids)
        gs, ge = sort(M, N, last["start"], last["end"], GROUPS)
        tell = lambda gs, ge: H.told([int(gs[ids["start"][x]]) if x[0] == "start" else 1000 + int(ge[ids["end"][x]]) for x in flat], key)
        r = np.random.default_rng(1)
        found = f"{tell(gs, ge) - np.mean([tell(r.permutation(gs), r.permutation(ge)) for _ in range(5)]):.3f}"
    return kind, name, f"{score[:, 0].mean():.4f}", f"{score[:, 0].std():.4f}", f"{score[:, 1].mean():.4f}", f"{score[:, 2].mean():.4f}", f"{mixed:.4f}", f"{score[:, 2].mean() - mixed:.4f}", found


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    T = importlib.import_module("texts_all")
    code = lambda P: [[[tuple(F.CUR.get(u, "*") for u in grid.currier_signs(w)) for w in l] for l in page] for page in P]
    T.cut.__defaults__ = (60000,)
    B = {k: [c for page in T.bible(sys.argv[1])["Bible, " + k] for l in page for w in l for c in re.sub(r"[\W\d_]", "", w)] for k in LANGS}
    jobs = []
    for way, said in (("A", "first way"), ("B", "second way")):
        dev = {p for p in T.DEV if T.CUR[p] == way}
        pages = {c: code(T.pages([l for l in T.copy(c) if l["page"] in dev])) for c in ("ZL", "IT")}
        jobs += [("Voynich", f"Voynich, {said}", pages["ZL"], None), ("Voynich", f"Voynich, second typed copy, {said}", pages["IT"], None)]
        for f in sorted((grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt")):
            jobs.append(("fake, says nothing", f"quimqu's fake {f.stem[-1]}, {said}", code(H.book(f, dev)[0]), None))
        for f in sorted(pathlib.Path(sys.argv[2]).glob("my fake ?.txt")) if len(sys.argv) > 2 else []:
            jobs.append(("fake, says nothing", f"{f.stem}, {said}", code(H.book(f, dev)[0]), None))
        for lang, s in B.items():
            for n in (10, 20, 40):
                for seed in (1, 2):
                    for jumbled in (False, True):
                        t = s[:2 * WORDS]
                        if jumbled:
                            random.Random(5).shuffle(t)
                        jobs.append((f"hidden {lang}, jumbled" if jumbled else f"hidden {lang}", f"{lang}, {n} choices, book {seed}, {said}", (pages["ZL"], [t[i:i + 2] for i in range(0, len(t), 2)], n, seed), t))
    print(len(jobs), "jobs", flush=True)
    out, rows = grid.ROOT / "meaning/parts-sort.tsv", []
    with cf.ProcessPoolExecutor(12) as ex:
        for q in ex.map(planted, jobs):
            rows.append(q)
            print(*q, sep="\t", flush=True)
            out.write_text("# written by tools/parts-sort.py\n" + "\n".join("\t".join(q) for q in [("kind", "text", "score", "spread", "inside", "across", "across_traded", "order", "found"), *rows]) + "\n", encoding="utf-8", newline="\n")


def planted(job):
    """Write the hidden book here, in the worker, then sort it."""
    kind, name, P, key = job
    return one((kind, name, Q.tuned(Q.kit(P[0]), *P[1:], True) if key else P, key))


if __name__ == "__main__":
    main()
