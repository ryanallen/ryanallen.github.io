"""Do long words sit near long words more in the Voynich than in any real text, however it is measured? Development pages.

    python voynich/tools/long-words-ways.py FOLDER        FOLDER as in texts_all.py

Six ways, all on neighbors in a line that are not the same word or a letter apart, all less the mean with the words of a page mixed up:
length      the usual correlation of the two lengths
rank        the same with lengths ranked, so very long words count no more than long ones
capped      lengths over 9 counted as 9
half, third, tenth    a long word (the longest half, third, tenth) followed by another: share, over luck, less 1
Every text is its first 12,000 words laid out in the Voynich's lines. Writes meaning/long-words-ways.tsv.
"""
import concurrent.futures as cf, importlib, pathlib, statistics as st, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
B = importlib.import_module("best-fake")
I = B.I
WAYS = ("length", "rank", "capped", "half", "third", "tenth")


def score(P):
    L = np.array([len(w) for w in I.flat(P)])
    order = np.sort(L)
    rank = {n: (np.searchsorted(order, n, "left") + np.searchsorted(order, n, "right")) / 2 for n in set(L.tolist())}
    cut = {}
    for k, q in (("half", .5), ("third", 1 / 3), ("tenth", .1)):
        cut[k] = min(set(L.tolist()), key=lambda n: abs((L >= n).mean() - q))

    def f(Q):
        A = np.array([(len(a), len(b)) for a, b in I.adjacent(Q) if I.off(a, b) > 1])
        x, y = A[:, 0], A[:, 1]
        c = lambda u, v: np.corrcoef(u, v)[0, 1]
        out = [c(x, y), c([rank[i] for i in x], [rank[i] for i in y]), c(np.minimum(x, 9), np.minimum(y, 9))]
        return np.array(out + [(y[x >= cut[k]] >= cut[k]).mean() for k in ("half", "third", "tenth")])
    import random
    r = random.Random(5)
    x, z = f(P), np.mean([f([I.shuffle_page(p, r) for p in P]) for _ in range(20)], 0)
    return [float(v) for v in np.concatenate([(x - z)[:3], (x / z)[3:] - 1])]


def main():
    V = {n: I.VOY[n] for n in ("ZL", "IT", "RF")}
    shape, k = [], 0
    for p in V["ZL"]:
        if k > 12000:
            break
        shape.append([len(l) for l in p])
        k += sum(shape[-1])
    N = sum(map(sum, shape))
    texts = {f"Voynich {n}, first half": B.layout(I.flat(P)[:N], shape) for n, P in V.items()}
    texts.update({f"Voynich {n}, last half": B.layout(I.flat(P)[-N:], shape) for n, P in V.items()})
    texts.update({n: B.layout(I.flat(B.read(n)[0])[:N], shape) for n in B.NAMES[1:]})
    own = len(texts)
    texts.update({n: B.layout(I.flat(P)[:N], shape) for n, P in I.real_texts().items() if len(I.flat(P)) >= N})
    with cf.ProcessPoolExecutor(12) as ex:
        R = dict(zip(texts, ex.map(score, texts.values())))
    (grid.ROOT / "meaning/long-words-ways.tsv").write_text("# written by tools/long-words-ways.py\ntext\t" + "\t".join(WAYS) + "\n" + "\n".join(n + "\t" + "\t".join(f"{v:.4f}" for v in x) for n, x in R.items()) + "\n", encoding="utf-8")
    real = {n: x for n, x in list(R.items())[own:]}
    print(" " * 26, " ".join(w.rjust(7) for w in WAYS), "|", len(real), "real texts,", N, "words each")
    for n, x in list(R.items())[:own]:
        print(n.ljust(26), " ".join(f"{v:+7.3f}" for v in x), "| real texts above", " ".join(str(sum(y[i] > v for y in real.values())) for i, v in enumerate(x)))
    for i, w in enumerate(WAYS):
        q = sorted(((x[i], n) for n, x in real.items()), reverse=True)
        print(w.ljust(8), "real middle", f"{st.median(a for a, _ in q):+.3f}", "highest", "; ".join(f"{n[:22]} {a:+.3f}" for a, n in q[:4]))


if __name__ == "__main__":
    main()
