
"""Break the code that builds each word from two parts. Is there a letter in the start of each Voynich word and another in its end?

    python voynich/tools/hidden-parts.py FOLDER          FOLDER as in texts_all.py

The code is the one in part-codes.py. Every word is cut into a start and an end, from the text alone. A hidden Markov model (hidden-letters.py) sorts
the starts and ends into letters, held to the way letters follow each other in Latin, Italian or German, on four fifths of the pages (every fifth page is
kept back, five times over) and keeps the best of 6 tries by those pages. The score is how much the letters help guess the parts on the kept pages, in
bits a part, against knowing only how common each part is among starts or among ends (that starts and ends take turns is known, so it earns nothing). A writer's habits help too, so the score that counts is the one above the same code with
its letters jumbled first, which has the same habits and says nothing. For hidden messages, the share of the letters found is given as well. Writes
meaning/hidden-parts.tsv.
"""
import collections, concurrent.futures as cf, importlib, pathlib, random, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
Q, H = importlib.import_module("part-codes"), importlib.import_module("hidden-letters")
F = Q.F
LANGS, TRIES, WORDS = ("Latin", "Italian", "German"), 6, 9000


def parts(P):
    """[pages: [lines: [parts]]] and where each part sits: (page, line, place in the line)."""
    words = collections.Counter(w for page in P for l in page for w in l if len(w) > 1)
    a, b = Q.cut(words)
    at = {w: max(range(1, len(w)), key=lambda i: a[w[:i]] * b[w[i:]]) for w in words}
    return [[[x for w in l for x in ((("start", w[:at[w]]), ("end", w[at[w]:])) if len(w) > 1 else (("whole", w),))] for l in page] for page in P]


def learn(seqs, sort, S, A, seed, pull=.5, rounds=60):
    """Baum-Welch with the moves known. sort: for each part number, 0 start, 1 end, 2 whole; each letter has its own odds within each sort."""
    r, V, K = np.random.default_rng(seed), len(sort), len(S)
    X, M = np.zeros((len(seqs), max(map(len, seqs))), int), np.zeros((len(seqs), max(map(len, seqs))), bool)
    for i, s in enumerate(seqs):
        X[i, :len(s)], M[i, :len(s)] = s, True
    count = np.bincount(X[M], minlength=V) + .1
    base = count / np.bincount(sort, count)[sort]
    norm = lambda B: B / np.array([np.bincount(sort, b, minlength=3) for b in B])[:, sort]
    B = norm(r.dirichlet(np.ones(K) * .5, V).T * base + 1e-9 * base)
    for _ in range(rounds):
        like, g, _, _ = H.pass_(X, M, S, A, B)
        N = np.zeros((V, K))
        np.add.at(N, X[M], g[M])
        B = norm(N.T + pull * base)
    return S, A, B, like, np.log2(base)


def one(job):
    name, kind, lang, P, key, (S, A, letters) = job
    L = [(p, l) for p, page in enumerate(parts(P)) for l in page if l]
    if key:  # every word has two parts and two letters
        ks, i = [], 0
        for _, l in L:
            ks.append(key[i:i + len(l)])
            i += len(l)
    gain, found = [], []
    for fold in range(5):
        out = lambda p: p % 5 == fold
        seen = collections.Counter(x for p, l in L if not out(p) for x in l)
        ids = {x: i + 3 for i, x in enumerate(x for x, c in seen.items() if c >= 3)}
        rare = {"start": 0, "end": 1, "whole": 2}
        num = lambda keep: [[ids.get(x, rare[x[0]]) for x in l] for p, l in L if out(p) == keep]
        train, test, V = num(False), num(True), len(ids) + 3
        sort = np.array([0, 1, 2] + [rare[x[0]] for x in ids])
        best = max((learn(train, sort, S, A, s) for s in range(TRIES)), key=lambda t: t[3])
        base = best[4]
        X, M = np.zeros((len(test), max(map(len, test))), int), np.zeros((len(test), max(map(len, test))), bool)
        for i, l in enumerate(test):
            X[i, :len(l)], M[i, :len(l)] = l, True
        like, g, _, _ = H.pass_(X, M, *best[:3])
        gain.append((like - base[X[M]].sum()) / M.sum())
        if key:
            found.append(H.told(g[M].argmax(1).tolist(), [x for (p, _), k in zip(L, ks) if out(p) for x in k]))
    return kind, name, lang, f"{np.mean(gain):.4f}", f"{np.std(gain):.4f}", f"{np.mean(found):.3f}" if found else ""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    T = importlib.import_module("texts_all")
    code = lambda P: [[[tuple(F.CUR.get(u, "*") for u in grid.currier_signs(w)) for w in l] for l in page] for page in P]
    T.cut.__defaults__ = (60000,)
    B = {k: [c for page in T.bible(sys.argv[1])["Bible, " + k] for l in page for w in l for c in re.sub(r"[\W\d_]", "", w)] for k in LANGS}
    habits, jobs = {k: H.letters(s[2 * WORDS:]) for k, s in B.items()}, []  # learned from the part of the Bible that is not hidden
    for way, said in (("A", "first way"), ("B", "second way")):
        pages = {c: code(T.pages([l for l in T.copy(c) if l["page"] in T.DEV and T.CUR[l["page"]] == way])) for c in ("ZL", "IT")}
        books = [("Voynich", f"Voynich, {said}", pages["ZL"], None), ("Voynich", f"Voynich, second typed copy, {said}", pages["IT"], None)]
        for f in sorted((grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt")):
            books.append(("fake, says nothing", f"fake {f.stem[-1]}, {said}", code(H.book(f, {p for p in T.DEV if T.CUR[p] == way})[0]), None))
        K = Q.kit(pages["ZL"])
        for lang, s in B.items():
            for n in (10, 20):
                for jumbled in (False, True):
                    t = s[:2 * WORDS]
                    if jumbled:
                        random.Random(5).shuffle(t)
                    P = Q.tuned(K, [t[i:i + 2] for i in range(0, len(t), 2)], n, 1)
                    books.append((f"hidden {lang}, jumbled" if jumbled else f"hidden {lang}", f"{lang}, {n} choices, {said}", P, t))
        jobs += [(name, kind, lang, P, key, habits[lang]) for kind, name, P, key in books for lang in LANGS]
    out = grid.ROOT / "meaning/hidden-parts.tsv"  # a run that stopped part way picks up where it left off
    rows = [tuple(l.split("\t")) for l in out.read_text(encoding="utf-8").splitlines()[2:]] if out.exists() else []
    done = {q[1:3] for q in rows}
    jobs = [j for j in jobs if (j[0], j[2]) not in done]
    print(len(jobs), "jobs", flush=True)
    with cf.ProcessPoolExecutor(12) as ex:
        for q in ex.map(one, jobs):
            rows.append(q)
            print(*q, sep="\t", flush=True)
            out.write_text("# written by tools/hidden-parts.py\n" + "\n".join("\t".join(q) for q in [("kind", "text", "habits", "score", "spread", "found"), *rows]) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

