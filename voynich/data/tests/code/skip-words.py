"""Do only some of the words count, like every third one, with the rest put in to hide them?

    python voynich/tools/skip-words.py FOLDER     FOLDER as in texts_all.py
    python voynich/tools/skip-words.py --self-test

For every step from 2 to 10 words, counting again at each line, paragraph, page or never, and for every word to start on: read off the words a person
with the key would read. If those are the message, the same two of them should follow each other again more than the padding does (pairs), and the same
words should come back more or less than in the padding (words). gap: the count for one start less the mean of the other starts, in standard deviations
of what 200 mixed books give. Mixing trades words inside a page: first words of lines with first words, last with last, the rest with the rest.
top_of_all: how often a mixed book has a gap as big anywhere among all the ways tried. Planted: a German Bible written into the real book at one such
place, each Bible word always the same Voynich word (words) or each Bible letter one of eight Voynich words (letters). my fake: 15 books my fake
maker wrote, with nothing in them. Development pages only. Writes meaning/skip-words.tsv.
"""
import collections, concurrent.futures as cf, importlib, pathlib, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT = pathlib.Path(__file__).resolve().parents[1]
CUTS, STEPS, MIX = ("line", "paragraph", "page", "book"), range(2, 11), 200


def lay(L):
    w, cls, at, para = [], [], [], 0
    for n, l in enumerate(L):
        para += bool(l["start"])
        for i, x in enumerate(l["w"]):
            w.append(x)
            cls.append((l["page"], 0 if i == 0 else 2 if i == len(l["w"]) - 1 else 1))
            at.append((n, para, l["page"], 0))
    return w, cls, at


def places(at):
    """For each way to count: a list per start of (indexes read, pairs of indexes read one after the other)."""
    out, B = {}, {}
    for c, how in enumerate(CUTS):
        s, b = 0, []
        for i in range(1, len(at) + 1):
            if i == len(at) or at[i][c] != at[s][c]:
                b.append((s, i))
                s = i
        for n in STEPS:
            S = []
            for r in range(n):
                q = [np.arange(x + r, e, n) for x, e in b]
                S.append((np.concatenate(q), np.concatenate([z[:-1] for z in q]), n))
            if min(len(x[1]) for x in S) >= 300:
                out[how, n] = S
    return out


def twice(c):
    return (c * (c - 1.0)).sum()


def gaps(v, P, V):
    r = []
    for S in P.values():
        W, D = [], []
        for idx, a, n in S:
            W.append(twice(np.bincount(v[idx], minlength=V)) / (len(idx) * (len(idx) - 1.0)))
            D.append(twice(np.unique(v[a] * V + v[a + n], return_counts=True)[1]) / (len(a) * (len(a) - 1.0)))
        for X in (W, D):
            X = np.array(X)
            r.append(X - (X.sum() - X) / (len(X) - 1))
    return np.concatenate(r)


def test(job):
    name, w, cls, at = job
    ids = {x: i for i, x in enumerate(sorted(set(w)))}
    v, V, P = np.array([ids[x] for x in w]), len(ids), places(at)
    G = collections.defaultdict(list)
    for i, c in enumerate(cls):
        G[c].append(i)
    G = [np.array(x) for x in G.values() if len(x) > 1]
    r, real, Z = np.random.default_rng(1), gaps(v, P, V), []
    for _ in range(MIX):
        z = v.copy()
        for x in G:
            z[x] = v[r.permutation(x)]
        Z.append(gaps(z, P, V))
    Z = np.array(Z)
    m, s = Z.mean(0), Z.std(0) + 1e-15
    what = [(how, n, k, st + 1) for how, n in P for k in ("words", "pairs") for st in range(n)]
    x, tops = np.abs((real - m) / s), np.abs((Z - m) / s).max(1)
    b = int(np.argmax(x))
    return (name, len(w), *what[b], float(x[b]), float(np.percentile(tops, 95)), float((1 + (tops >= x[b]).sum()) / (MIX + 1)))


def plant(L, bible, how, step, start, kind, seed=3):
    w, cls, at = lay(L)
    r, c = np.random.default_rng(seed), CUTS.index(how)
    voc = [x for x, _ in collections.Counter(w).most_common()]
    if kind == "words":
        ranks = [x for x, _ in collections.Counter(bible).most_common()]
        to = {b: [voc[i % len(voc)]] for i, b in enumerate(ranks)}
        text = bible
    else:
        text = [ch for x in bible for ch in x]
        some = r.permutation(voc[:8 * len(set(text))])
        to = {ch: list(some[i * 8:i * 8 + 8]) for i, ch in enumerate(sorted(set(text)))}
    k, seen, last = 0, 0, None
    for i, a in enumerate(at):
        seen, last = (0 if a[c] != last else seen + 1), a[c]
        if seen % step == start:
            o = to[text[k % len(text)]]
            w[i] = str(o[r.integers(len(o))])
            k += 1
    return w, cls, at


def main():
    fake = importlib.import_module("coin-code").fake
    B = T.bible(sys.argv[1])
    german = [T.norm(w) for p in B["Bible, German"] for l in p for w in l]
    german = [w for w in german if w]
    L = T.copy("ZL")
    jobs = [(f"Voynich {c}", *lay(T.copy(c))) for c in ("ZL", "IT", "RF")]
    for kind in ("words", "letters"):
        for how in CUTS:
            for step in (2, 3, 5, 8):
                jobs.append((f"planted {kind}, every {step}, new at each {how}", *plant(L, german, how, step, 1, kind)))
    for d in ("hid2", "back-full", "first2"):
        for f in sorted((ROOT / "sources/controls/hidden" / d).glob("*.txt")):
            if "letter" not in f.stem:
                jobs.append((f"my fake ({d.replace('hid2', 'plain')} {f.stem.split()[-1]})", *lay(fake(f))))
    with cf.ProcessPoolExecutor(8) as ex:
        R = []
        for x in ex.map(test, jobs):
            R.append(x)
            print(x[0].ljust(48), *x[1:6], f"gap {x[6]:.1f}  bar {x[7]:.1f}  top {x[8]:.3f}", flush=True)
    (ROOT / "meaning/skip-words.tsv").write_text("# written by tools/skip-words.py\ntext\twords\tcounting_again_at_each\tevery\twhat_differs\tstart_on\tbiggest_gap\tmixed_books_reach\ttop_of_all\n" + "\n".join("\t".join(f"{v:.3g}" if isinstance(v, float) else str(v) for v in x) for x in R) + "\n", encoding="utf-8", newline="\n")


def self_test():
    r = np.random.default_rng(0)
    voc = [f"w{i}" for i in range(400)]
    p = 1 / np.arange(1, 401); p /= p.sum()
    L = [{"page": f"p{i // 25}", "start": i % 5 == 0, "w": list(r.choice(voc, 10, p=p))} for i in range(1200)]
    text = []
    for _ in range(3000):
        a = r.choice(voc, p=p)
        text += [a, voc[(voc.index(a) * 7 + 3) % 400]]
    none, yes = test(("none", *lay(L))), test(("yes", *plant(L, text, "line", 3, 1, "words")))
    assert none[8] > .02, none
    assert yes[2:4] == ("line", 3) and yes[8] < .01, yes
    print("self-test: 2 of 2", none[6:], yes[1:])


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main()
