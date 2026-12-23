"""Is the Voynich in a code that starts over on each line? Four codes of that kind, a solver for each, and what is left to gain by undoing them.

    python voynich/tools/line-code.py FOLDER          FOLDER as in texts_all.py

Every code swaps letters by a secret alphabet, and which alphabet depends on something that starts over with the line:
  before    only a word's first letter is coded; the alphabet is picked by the last letter of the word before
  word      only a word's first letter is coded; the alphabet is picked by the word's number in the line
  whole     every letter of the word is coded; the alphabet is picked by the word's number in the line
  letter    every letter is coded; the alphabet is picked by the letter's number in the line
The alphabets are random, so the solver can't lean on ABC order. It needs no language: under the right alphabets the same words (before, word) or
the same letter pairs (whole, letter) keep coming back. It learns all the alphabets on four fifths of the pages by best matching (the Hungarian
method, over and over, from several starts), and is scored on the rest.

undo: bits saved a word, on pages it never saw, by undoing the code, against leaving the text alone. habit (before, word): bits saved by only
knowing that some first letters like that place or neighbor, with no code. A code gives undo far above habit. right: share of coded letters put
back where they came from, up to one renaming of the alphabet. The plain texts are laid out in the Voynich's own lines.
Pages written the first and second way apart. Voynich letters: ch, sh and the crossed tall letters count as one each. Writes meaning/line-code.tsv.
"""
import collections, concurrent.futures as cf, pathlib, random, sys
import numpy as np
from scipy.optimize import linear_sum_assignment
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT = pathlib.Path(__file__).resolve().parents[1]
CODES, FOLDS, STARTS, TOP = ("before", "word", "whole", "letter"), 5, 4, {"word": 8, "whole": 8, "letter": 40}
JOIN = (("cth", "T"), ("ckh", "K"), ("cph", "P"), ("cfh", "F"), ("ch", "C"), ("sh", "S"))


def voynich(w):
    for a, b in JOIN:
        w = w.replace(a, b)
    return w


def keyed(P, code, S):
    """One row a coded letter: page, key, letter, and its place: the rest of the word (first-letter codes) or the letters each side."""
    ids, rows, rest = {c: i + 1 for i, c in enumerate(S)}, [], {}
    for p, page in enumerate(P):
        for l in page:
            n, last = 0, 0
            for i, w in enumerate(l):
                x = [ids[c] for c in w]
                if code in ("before", "word"):
                    rows.append((p, last if code == "before" else min(i, TOP["word"] - 1), x[0], rest.setdefault(w[1:], len(rest)), ids.get(w[1:2], 0)))
                else:
                    for j, c in enumerate(x):
                        rows.append((p, min(i, TOP["whole"] - 1) if code == "whole" else min(n, TOP["letter"] - 1), c, int(j == 0), int(j == len(x) - 1)))
                        n += 1
                last = x[-1]
    return np.array(rows)


def encode(P, code, r):
    S = sorted({c for p in P for l in p for w in l for c in w})
    alph = collections.defaultdict(lambda: dict(zip(S, r.sample(S, len(S)))))
    out = []
    for page in P:
        out.append([])
        for l in page:
            o, last, n = [], "", 0
            for i, w in enumerate(l):
                if code == "before":
                    w = alph[last][w[0]] + w[1:]
                elif code == "word":
                    w = alph[min(i, TOP["word"] - 1)][w[0]] + w[1:]
                elif code == "whole":
                    w = "".join(alph[min(i, TOP["whole"] - 1)][c] for c in w)
                else:
                    w, n = "".join(alph[min(n + j, TOP["letter"] - 1)][c] for j, c in enumerate(w)), n + len(w)
                o.append(w)
                last = w[-1]
            out[-1].append(o)
    return out


class First:
    """How well first letters fit the rest of their words."""
    def __init__(s, D, V):
        s.D, s.V, s.R = D, V, D[:, 3].max() + 1

    def table(s, x, on):
        D, V = s.D, s.V
        near = np.full((V, V), .1)
        np.add.at(near, (D[on, 4], x[on]), 1)
        near /= near.sum(1, keepdims=True)
        lead = np.zeros(s.R, int)
        lead[D[:, 3]] = D[:, 4]
        c = 3 * near[lead]
        np.add.at(c, (D[on, 3], x[on]), 1)
        return np.log2(c / c.sum(1, keepdims=True))

    def costs(s, x, on, K):
        U, c = s.table(x, on), np.zeros((K, s.V, s.V))
        np.add.at(c, (s.D[on, 1], s.D[on, 2]), U[s.D[on, 3]])
        return c

    def score(s, x, on, off):
        return s.table(x, on)[s.D[off, 3], x[off]].sum()


class Pairs:
    """How well letters fit the letters beside them inside a word. 0 is the edge of a word."""
    def __init__(s, D, V):
        s.D, s.V = D, V
        s.first, s.last = D[:, 3] == 1, D[:, 4] == 1

    def sides(s, x):
        a, b = np.roll(x, 1), np.roll(x, -1)
        a[s.first], b[s.last] = 0, 0
        return a, b

    def table(s, x, on):
        a, _ = s.sides(x)
        c = np.full((s.V, s.V), .2)
        np.add.at(c, (a[on], x[on]), 1)
        e = on & s.last
        np.add.at(c, (x[e], np.zeros(e.sum(), int)), 1)
        return np.log2(c / c.sum(1, keepdims=True))

    def costs(s, x, on, K):
        U, c = s.table(x, on), np.zeros((K, s.V, s.V))
        a, b = s.sides(x)
        np.add.at(c, (s.D[on, 1], s.D[on, 2]), U[a[on]] + U.T[b[on]])
        return c

    def score(s, x, on, off):
        U = s.table(x, on)
        a, _ = s.sides(x)
        return U[a[off], x[off]].sum() + U[x[off & s.last], 0].sum()


def solve(M, on, K, V, r):
    """The best alphabets by the learning pages. They start as no change at all, then as common letters matched to common ones, then at random."""
    D, best = M.D, None
    freq = np.zeros((K, V))
    np.add.at(freq, (D[on, 1], D[on, 2]), 1)
    whole = np.argsort(-freq.sum(0)[1:]) + 1
    for start in range(STARTS):
        A = np.tile(np.arange(V), (K, 1))
        for k in range(K):
            if start == 1:
                A[k, np.argsort(-freq[k, 1:]) + 1] = whole
            elif start > 1:
                A[k, np.argsort(-freq[k, 1:] * r.lognormal(0, .5, V - 1)) + 1] = whole
        x, top = A[D[:, 1], D[:, 2]], -np.inf
        for _ in range(60):
            c, old = M.costs(x, on, K), A.copy()
            turn = range(K) if _ % 2 == 0 or M.__class__ is First else r.permutation(K)[:max(1, K // 2)]
            for k in turn:
                f, g = linear_sum_assignment(-c[k, 1:, 1:])
                A[k, f + 1] = g + 1
            x = A[D[:, 1], D[:, 2]]
            now = M.score(x, on, on)
            if now <= top + 1e-6 and _ > 6:
                if now < top:
                    A = old
                    x = A[D[:, 1], D[:, 2]]
                break
            top = max(top, now)
        now = M.score(x, on, on)
        if best is None or now > best[0]:
            best = now, A.copy()
    return best[1]


def right(A, D, plain, off):
    """Share of letters put back, after the one renaming of the alphabet that suits them best."""
    V = max(A.shape[1], plain.max() + 1)
    c = np.zeros((V, V))
    np.add.at(c, (A[D[off, 1], D[off, 2]], plain[off]), 1)
    f, g = linear_sum_assignment(-c)
    return c[f, g].sum() / off.sum()


def one(job):
    name, code, P, plain = job
    S = sorted({c for p in P for l in p for w in l for c in w})
    D, V, r = keyed(P, code, S), len(S) + 1, np.random.default_rng(5)
    K = V if code == "before" else TOP[code]
    M = (First if code in ("before", "word") else Pairs)(D, V)
    true = keyed(plain, code, S)[:, 2] if plain else None
    order = list(range(len(P)))
    random.Random(3).shuffle(order)
    undo = habit = words = 0
    ok = []
    for fold in range(FOLDS):
        off = np.isin(D[:, 0], order[fold::FOLDS])
        on = ~off
        A = solve(M, on, K, V, r)
        alone = M.score(D[:, 2], on, off)
        undo += M.score(A[D[:, 1], D[:, 2]], on, off) - alone
        if M.__class__ is First:
            U = M.table(D[:, 2], on)
            c = np.full((K, V), .5)
            np.add.at(c, (D[on, 1], D[on, 2]), 1)
            L = U[D[off, 3]] + np.log2(c / c.sum(1, keepdims=True))[D[off, 1]] - np.log2(c.sum(0) / c.sum())
            habit += (L[np.arange(len(L)), D[off, 2]] - np.log2((2 ** L).sum(1))).sum() - alone
        words += sum(len(l) for p in order[fold::FOLDS] for l in P[p])
        if plain:
            ok.append(right(A, D, true, off))
    return name, code, undo / words, habit / words if M.__class__ is First else None, float(np.mean(ok)) if ok else None


def lay(ws, P):
    """Words in the lines of another book."""
    it = iter(ws)
    out = [[[w for w in (next(it, None) for _ in l) if w] for l in p] for p in P]
    return [[l for l in p if l] for p in out]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    T.cut.__defaults__ = (60000,)
    B = T.bible(sys.argv[1])
    B = {n: [w for p in B["Bible, " + n] for l in p for w in l] for n in ("Latin", "Italian", "German")}
    jobs = []
    for way, say in (("B", "second way"), ("A", "first way")):
        shape = None
        for c, title in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy")):
            P = [[[voynich(w) for w in l] for l in p] for p in T.pages([l for l in T.copy(c) if T.CUR[l["page"]] == way])]
            shape = shape or P
            jobs += [(f"{title}, {say}", k, P, None) for k in CODES]
        for i in range(1, 4):
            f = ROOT / f"sources/controls/quimqu-skribe/repo/scribe/manuscript_out/scribe_seed{i}.txt"
            P = [[[voynich(w) for w in l] for l in p] for p in fake(f, way)]
            jobs += [(f"quimqu's fake {i}, {say}", k, P, None) for k in CODES]
        for n, ws in B.items():
            P = lay(ws, shape)
            jobs += [(f"{n}, not in a code, laid out like the {say}", k, P, None) for k in CODES]
            jobs += [(f"{n} in this code, laid out like the {say}", k, encode(P, k, random.Random(9)), P) for k in CODES]
    with cf.ProcessPoolExecutor(8) as ex:
        R = list(ex.map(one, jobs))
    with open(ROOT / "meaning/line-code.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/line-code.py\ntext\tcode\tundo\thabit\tright\n")
        for n, k, u, h, ok in R:
            q = "\t".join((n, k, f"{u:.3f}", "" if h is None else f"{h:.3f}", "" if ok is None else f"{ok:.2f}"))
            f.write(q + "\n")
            print(q)


def fake(path, way):
    import re
    g = collections.OrderedDict()
    for t in path.read_text(encoding="utf-8").splitlines():
        q = re.match(r"<([^.>]+)\.[^>]*>\s*(.*)", t)
        if q and q[1] in T.DEV and T.CUR[q[1]] == way:
            w = [x for x in re.split(r"[.]|<->", re.sub(r"<[%$]>", "", q[2])) if x]
            if w:
                g.setdefault(q[1], []).append(w)
    return list(g.values())


if __name__ == "__main__":
    main()
