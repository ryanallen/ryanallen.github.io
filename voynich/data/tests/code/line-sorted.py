"""Were the words of each line put in ABC order before they were written down? Philip Neal's idea (mailing list, 4 February 2003).

    python voynich/tools/line-sorted.py FOLDER     FOLDER as in texts_all.py
    python voynich/tools/line-sorted.py --self-test

In a sorted line two copies of a word always stand side by side, whatever the alphabet and however the letters were swapped.
together: of the word pairs that are the same word twice on one line, how many stand side by side, and how many do when the line's words are mixed up.
in_order: learn the best order of the starting signs from half the pages (which sign's words come before which), then the share of word pairs on the
other half of the pages that stand in that order; 50 is a coin toss, 100 is sorted. mixed: the same with each line mixed up. inside: the same without
the first and last word of each line, whose signs have habits of their own. Sorted controls: the real Voynich with each line sorted by a jumbled
alphabet, and Bibles laid out on the Voynich's lines, sorted and not. Development pages only. Writes meaning/line-sorted.tsv.
"""
import collections, importlib, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid, texts_all as T
ROOT = pathlib.Path(__file__).resolve().parents[1]


def together(P, r=None):
    near = n = 0
    for p in P:
        for l in p:
            l = list(r.permutation(l)) if r is not None else l
            at = collections.defaultdict(list)
            for i, w in enumerate(l):
                at[w].append(i)
            if len(l) > 2:
                for x in at.values():
                    if len(x) > 1:
                        n += len(x) - 1
                        near += sum(b - a == 1 for a, b in zip(x, x[1:]))
    return 100 * near / max(1, n), n


def before(P, first, names):
    M, ix = np.zeros((len(names), len(names))), {s: i for i, s in enumerate(names)}
    for p in P:
        for l in p:
            q = [ix[first(w)] for w in l if first(w) in ix]
            for i in range(len(q)):
                for j in range(i + 1, len(q)):
                    M[q[i], q[j]] += 1
    np.fill_diagonal(M, 0)
    return M


def best(M):
    """The order of signs that most word pairs agree with: start from who comes first most often, then move one sign at a time."""
    n, D = len(M), M - M.T
    o = list(np.argsort(-(D / (M + M.T + 1)).sum(1)))
    while True:
        gain = (1e-9, None)
        for i in range(n):
            rest = o[:i] + o[i + 1:]
            for j in range(n):
                g = sum(D[o[i], x] for x in rest[j:i]) if j < i else -sum(D[o[i], x] for x in rest[i:j])
                if g > gain[0]:
                    gain = (g, rest[:j] + [o[i]] + rest[j:])
        if gain[1] is None:
            return o
        o = gain[1]


def agree(P, first):
    k = collections.Counter(first(w) for p in P for l in p for w in l)
    tot = sum(k.values())
    names = [s for s, c in k.most_common() if c >= tot / 100]
    a, b = before(P[::2], first, names), before(P[1::2], first, names)
    ok = n = 0
    for x, y in ((a, b), (b, a)):
        o = best(x)
        y = y[np.ix_(o, o)]
        ok += np.triu(y, 1).sum()
        n += y.sum()
    return 100 * ok / n


def row(name, P, first):
    r = np.random.default_rng(1)
    mix = [[list(r.permutation(l)) for l in p] for p in P]
    t, n = together(P)
    tm = np.mean([together(P, np.random.default_rng(s))[0] for s in range(50)])
    return name, n, t, float(tm), float(agree(P, first)), float(agree(mix, first)), float(agree([[l[1:-1] for l in p] for p in P], first))


def main():
    fake = importlib.import_module("coin-code").fake
    eva = lambda w: (grid.eva_signs(w) or ["?"])[0]
    R = []

    def add(*a):
        R.append(row(*a))
        x = R[-1]
        print(x[0].ljust(44), x[1], " ".join(f"{v:.1f}" for v in x[2:]), flush=True)
    for c in ("ZL", "IT", "RF"):
        add(f"Voynich {c}", T.pages(T.copy(c)), eva)
    P = T.pages(T.copy("ZL"))
    abc = sorted({s for p in P for l in p for w in l for s in grid.eva_signs(w)})
    rank = {s: i for i, s in enumerate(np.random.default_rng(5).permutation(abc))}
    add("Voynich ZL, each line sorted", [[sorted(l, key=lambda w: [rank[s] for s in grid.eva_signs(w)]) for l in p] for p in P], eva)
    B = T.bible(sys.argv[1])
    for k in ("Bible, German", "Bible, Latin", "Bible, Italian", "Bible, French", "Bible, Hebrew", "Bible, Czech"):
        if k not in B:
            continue
        ws = iter([w for w in (T.norm(w) for p in B[k] for l in p for w in l) if w])
        Q = [[[w for _, w in zip(range(len(l)), ws)] for l in p] for p in P]
        Q = [q for q in ([l for l in p if l] for p in Q) if q]
        add(k, Q, lambda w: w[0])
        add(k + ", each line sorted", [[sorted(l) for l in p] for p in Q], lambda w: w[0])
    for d in ("hid2", "back-full", "first2"):
        for f in sorted((ROOT / "sources/controls/hidden" / d).glob("*.txt")):
            if "letter" not in f.stem:
                add(f"my fake ({d.replace('hid2', 'plain')} {f.stem.split()[-1]})", T.pages(fake(f)), eva)
    (ROOT / "meaning/line-sorted.tsv").write_text("# written by tools/line-sorted.py\ntext\tsame_word_twice_on_a_line\tside_by_side\tside_by_side_mixed\tin_order\tin_order_mixed\tin_order_inside\n" + "\n".join("\t".join(f"{v:.1f}" if isinstance(v, float) else str(v) for v in x) for x in R) + "\n", encoding="utf-8", newline="\n")


def self_test():
    r = np.random.default_rng(0)
    P = [[list(r.choice(list("abcdefghij"), 8)) for _ in range(20)] for _ in range(40)]
    a, b = row("", P, lambda w: w[0]), row("", [[sorted(l) for l in p] for p in P], lambda w: w[0])
    assert 47 < a[4] < 53 and b[2] == 100 and b[4] > 99.9, (a, b)
    print("self-test: 3 of 3", a[1:], b[1:])


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main()
