"""Could each line be real words put in a mixed-up order? And do the letters where two words meet explain how often a word is written twice in a row?

    python voynich/tools/mixed-lines.py FOLDER     FOLDER as in texts_all.py
    python voynich/tools/mixed-lines.py --self-test

joined: how much the last letter of a word tells about the first letter of the next one, in bits, on one line. mixed and mixed_most: the same with every
line's words in random order, 200 times, middle and highest. Mixing words leaves nothing, so a text far over mixed_most wasn't mixed, or was changed after.
twice: of a word's copies on one line, how many of 100 touch. twice_mixed: the same with each line in random order. twice_joined: the same with each line in
an order picked so that last and first letters meet as often as they do in the text and nothing else is kept (swaps on a line, weights fitted in 12
rounds). joined_reached: the bits those orders reach, which should be close to joined. Development pages only. Writes meaning/mixed-lines.tsv.
"""
import collections, concurrent.futures as cf, importlib, math, pathlib, random, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = importlib.import_module("doubled-words")


def meet(L):
    return collections.Counter((a[-1], b[0]) for l in L for a, b in zip(l, l[1:]))


def bits(c):
    n, x, y = sum(c.values()), collections.Counter(), collections.Counter()
    for (a, b), k in c.items():
        x[a] += k
        y[b] += k
    return sum(k / n * math.log2(k * n / (x[a] * y[b])) for (a, b), k in c.items() if k)


def twice(L):
    c, n = D.gaps(L)
    return 100 * c[0] / max(1, n)


def swaps(L, W, r, sweeps):
    for l in L:
        n = len(l)
        for _ in range(sweeps * n):
            i, j = r.randrange(n), r.randrange(n)
            if i == j:
                continue
            at = {k for k in (i - 1, i, j - 1, j) if 0 <= k < n - 1}
            s = lambda: sum(W.get((l[k][-1], l[k + 1][0]), 0) for k in at)
            a = s()
            l[i], l[j] = l[j], l[i]
            d = s() - a
            if d < 0 and r.random() >= math.exp(d):
                l[i], l[j] = l[j], l[i]


def one(job):
    name, kind, L = job
    r = random.Random(1)
    L = [list(l) for l in L if len(l) > 2]
    real = meet(L)
    Z = [[r.sample(l, len(l)) for l in L] for _ in range(200)]
    z = [bits(meet(m)) for m in Z]
    M, W, keep, got = Z[0], collections.defaultdict(float), [], []
    pairs = {(a[-1], b[0]) for l in L for a in l for b in l}
    for step in range(12):
        swaps(M, W, r, 3)
        now = meet(M)
        for p in pairs:
            W[p] += .8 * math.log((real[p] + .5) / (now[p] + .5))
    for _ in range(20):
        swaps(M, W, r, 2)
        keep.append(twice(M))
        got.append(bits(meet(M)))
    n = D.gaps(L)[1]
    return name, kind, n, bits(real), float(np.mean(z)), max(z), float(np.mean(got)), twice(L), float(np.mean([twice(m) for m in Z[:40]])), float(np.mean(keep)), min(keep), max(keep)


def main():
    F, J = sys.argv[1], []
    M = importlib.import_module("middles")
    S = importlib.import_module("same-company")
    shape = [len(l["w"]) for l in T.copy("ZL")]
    for c in ("ZL", "IT", "RF"):
        L = T.copy(c)
        J.append((f"Voynich {c}", "Voynich", [l["w"] for l in L]))
        J += [(f"Voynich {c}, way {w}", "Voynich", [l["w"] for l in L if T.CUR.get(l["page"]) == w]) for w in "AB"]
    B = T.bible(F)
    for k in ("Bible, German", "Bible, Latin", "Bible, Italian", "Bible, French", "Bible, Hebrew", "Bible, Czech", "Bible, Indonesian"):
        if k in B:
            L = D.on_lines([w for w in (T.norm(w) for p in B[k] for l in p for w in l) if w], shape)
            r = random.Random(4)
            J += [(k, "language", L), (k + ", words of each line mixed", "mixed", [r.sample(l, len(l)) for l in L])]
    J += [(f"quimqu fake {i + 1}", "fake", [l for p in M.fake(k).values() for l in p]) for i, k in enumerate(M.FAKES)]
    J += [(f"my fake {f.stem.split()[-1]}", "our fake", [l for P in S.coded(f).values() for p in P for l in p]) for f in sorted((ROOT / "sources/controls/hidden/back-full").glob("full*.txt"))]
    with cf.ProcessPoolExecutor(8) as ex:
        R = list(ex.map(one, J))
    (ROOT / "meaning/mixed-lines.tsv").write_text("# written by tools/mixed-lines.py\ntext\tkind\tword_twice_on_a_line\tjoined\tmixed\tmixed_most\tjoined_reached\ttwice\ttwice_mixed\ttwice_joined\ttwice_joined_low\ttwice_joined_high\n" + "\n".join("\t".join(f"{v:.3g}" if isinstance(v, float) else str(v) for v in x) for x in R) + "\n", encoding="utf-8", newline="\n")
    for x in R:
        print(x[0].ljust(44), x[2], " ".join(f"{v:.3f}" for v in x[3:7]), "|", " ".join(f"{v:.1f}" for v in x[7:]))


def self_test():
    r = random.Random(0)
    V = [a + b for a in "abcdef" for b in "uvwxyz"]
    flat = [[r.choice(V) for _ in range(9)] for _ in range(1500)]
    tied = []
    for _ in range(1500):
        l = [r.choice(V)]
        while len(l) < 9:
            w = r.choice(V)
            if "abcdef".index(w[0]) != "uvwxyz".index(l[-1][-1]) or r.random() < .2:
                l.append(w)
        tied.append(l)
    a, b = one(("", "", flat)), one(("", "", tied))
    assert a[3] <= a[5] * 1.1 and b[3] > 3 * b[5] and abs(b[6] - b[3]) < .1 * b[3] and b[10] - 1 <= b[7] <= b[11] + 1, (a, b)
    print("self-test: 4 of 4", [round(v, 3) for v in b[3:]])


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main()
