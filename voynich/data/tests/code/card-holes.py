"""Is there a message under a card with holes, laid over each page the same way, so only the words that show through count?

    python voynich/tools/card-holes.py FOLDER     FOLDER as in texts_all.py
    python voynich/tools/card-holes.py --self-test

Claus Anders and his daughter thought of such a card on the mailing list on 19 August 2001. If one was used, the words in the holes are the message and
the rest is padding, so the same spot on different pages should hold the same words more often than a spot one line up or down does. A spot is a line's
number on the page and either the word's number on the line (counted) or how far along the line it starts, in steps of six letters (measured).
Left out: lines that start a paragraph, and the first and last word of each line, which have habits of their own.
score: how often two pages have the same word in the same spot, in standard deviations above 400 books where the words of a page trade places with
others in the same column. Planted: a German Bible written into the holes of a random card, each Bible word always the same Voynich word (words) or each
Bible letter one of eight Voynich words (letters). my fake: 15 books my fake maker wrote. Development pages only. Writes meaning/card-holes.tsv.
"""
import collections, concurrent.futures as cf, importlib, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT = pathlib.Path(__file__).resolve().parents[1]
MIX = 400


def lay(L, how):
    """Every usable word: the word, its page, line number and column, and where it sits in L."""
    out, page, n = [], None, 0
    for k, l in enumerate(L):
        n = n + 1 if l["page"] == page else 0
        page, x = l["page"], 0
        for i, w in enumerate(l["w"]):
            if not l["start"] and 0 < i < len(l["w"]) - 1:
                out.append((w, page, n, i if how == "counted" else x // 6, k, i))
            x += len(w) + 1
    return out


def score(v, cell, V):
    c = np.unique(cell * V + v, return_counts=True)[1].astype(float)
    n = np.unique(cell, return_counts=True)[1].astype(float)
    return (c * (c - 1)).sum() / (n * (n - 1)).sum()


def test(job):
    name, L, how = job
    X = lay(L, how)
    ids = {w: i for i, w in enumerate(sorted({x[0] for x in X}))}
    v, V = np.array([ids[x[0]] for x in X]), len(ids)
    cell = np.array([x[2] * 100 + x[3] for x in X])
    G = collections.defaultdict(list)
    for i, x in enumerate(X):
        G[x[1], x[3]].append(i)
    G = [np.array(g) for g in G.values() if len(g) > 1]
    r, real, Z = np.random.default_rng(1), score(v, cell, V), []
    for _ in range(MIX):
        z = v.copy()
        for g in G:
            z[g] = v[r.permutation(g)]
        Z.append(score(z, cell, V))
    Z = np.array(Z)
    return name, how, len(X), float(real * 100), float(Z.mean() * 100), float((real - Z.mean()) / Z.std()), float((1 + (Z >= real).sum()) / (MIX + 1))


def plant(L, bible, share, kind, how, seed=3):
    r = np.random.default_rng(seed)
    X = lay(L, how)
    voc = [w for w, _ in collections.Counter(x[0] for x in X).most_common()]
    if kind == "words":
        text = bible
        to = {b: [voc[i % len(voc)]] for i, (b, _) in enumerate(collections.Counter(bible).most_common())}
    else:
        text = [c for w in bible for c in w]
        some = r.permutation(voc[:8 * len(set(text))])
        to = {c: list(some[i * 8:i * 8 + 8]) for i, c in enumerate(sorted(set(text)))}
    holes = {(a, b) for a in range(80) for b in range(60) if r.random() < share}
    L = [dict(l, w=list(l["w"])) for l in L]
    k = 0
    for w, page, n, col, line, i in X:
        if (n, col) in holes:
            o = to[text[k % len(text)]]
            L[line]["w"][i] = str(o[r.integers(len(o))])
            k += 1
    return L


def main():
    fake = importlib.import_module("coin-code").fake
    german = [w for w in (T.norm(w) for p in T.bible(sys.argv[1])["Bible, German"] for l in p for w in l) if w]
    L, jobs = T.copy("ZL"), []
    for how in ("counted", "measured"):
        jobs += [(f"Voynich {c}", T.copy(c), how) for c in ("ZL", "IT", "RF")]
        for kind in ("words", "letters"):
            for share, say in ((1 / 2, "1 word in 2"), (1 / 3, "1 word in 3"), (1 / 5, "1 word in 5"), (1 / 10, "1 word in 10")):
                jobs.append((f"planted {kind}, {say}", plant(L, german, share, kind, how), how))
        for d in ("hid2", "back-full", "first2"):
            for f in sorted((ROOT / "sources/controls/hidden" / d).glob("*.txt")):
                if "letter" not in f.stem:
                    jobs.append((f"my fake ({d.replace('hid2', 'plain')} {f.stem.split()[-1]})", fake(f), how))
    with cf.ProcessPoolExecutor(8) as ex:
        R = []
        for x in ex.map(test, jobs):
            R.append(x)
            print(x[0].ljust(32), x[1].ljust(9), x[2], f"same {x[3]:.3f}%  mixed {x[4]:.3f}%  score {x[5]:.1f}  p {x[6]:.3f}", flush=True)
    (ROOT / "meaning/card-holes.tsv").write_text("# written by tools/card-holes.py\ntext\tspots\twords\tsame_word_in_same_spot\tmixed\tscore\tby_accident\n" + "\n".join("\t".join(f"{v:.3g}" if isinstance(v, float) else str(v) for v in x) for x in R) + "\n", encoding="utf-8", newline="\n")


def self_test():
    r = np.random.default_rng(0)
    voc = [f"w{i}" for i in range(400)]
    p = 1 / np.arange(1, 401); p /= p.sum()
    L = [{"page": f"p{i // 25}", "start": i % 25 == 0, "w": list(r.choice(voc, 10, p=p))} for i in range(2500)]
    none, yes = test(("none", L, "counted")), test(("yes", plant(L, list(r.choice(list("abcdefgh"), 5000)), 1 / 3, "letters", "counted"), "counted"))
    assert none[6] > .02 and yes[5] > 6, (none, yes)
    print("self-test: 2 of 2", none[5:], yes[5:])


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main()
