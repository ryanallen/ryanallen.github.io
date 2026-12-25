"""Does the Voynich swap letters from page to page, the way a code with a new key on each page does?

    python voynich/tools/page-key.py FOLDER     FOLDER as in texts_all.py
    python voynich/tools/page-key.py --self-test

Nick Pelling (21 January 2002) and Julian Bunn (23 April 2012) wondered on the mailing list if the key changes from page to page. For every working page with 300 signs
or more: learn which sign follows which on the other pages written the same way (A or B), then see if this page fits them better once two of its
signs trade places everywhere on it, for every two signs that make up 1% of the text or more. best: bits gained by the best trade. A page counts as
changed when the best trade gains more than 10 bits, a thousand to one. Then the same with 2 pairs of signs traded on purpose on a random half of the
pages, to see how many of those the count finds. Two typed copies, and old languages laid out on the same page sizes. Development pages only.
Writes meaning/page-key.tsv and meaning/page-key-pages.tsv.
"""
import collections, itertools, pathlib, random, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid, texts_all as T
ROOT = pathlib.Path(__file__).resolve().parents[1]
BAR = 10


def signs(P, voy):
    return [[["_"] + [s for w in l for s in ((grid.eva_signs(w) if voy else list(w)) + ["_"])] for l in p] for p in P]


def counts(p, ix):
    c = np.zeros((len(ix), len(ix)))
    for l in p:
        for a, b in zip(l, l[1:]):
            c[ix[a], ix[b]] += 1
    return c


def fits(C, common):
    """For each page: the bits gained by the best trade of two signs, and which."""
    tot, out, n = sum(C), [], C[0].shape[0]
    pairs = list(itertools.combinations(common, 2))
    for c in C:
        o = tot - c + .5
        L = np.log2(o / o.sum(1, keepdims=True))
        base, best = (c * L).sum(), (-1e9, None)
        for a, b in pairs:
            q = np.arange(n)
            q[a], q[b] = b, a
            g = (c * L[np.ix_(q, q)]).sum() - base
            if g > best[0]:
                best = (g, (a, b))
        out.append(best)
    return out


def swap(p, m):
    return [[m.get(s, s) for s in l] for l in p]


def run(P, voy, seed=1):
    S = [p for p in signs(P, voy) if sum(len(l) for l in p) >= 300]
    if len(S) < 8:
        return None
    k = collections.Counter(s for p in S for l in p for s in l)
    names = sorted(k)
    ix = {s: i for i, s in enumerate(names)}
    common = [ix[s] for s in names if s != "_" and k[s] >= .01 * sum(k.values())]
    real = fits([counts(p, ix) for p in S], common)
    r, hit, planted, false, plain = random.Random(seed), 0, 0, 0, 0
    for _ in range(5):
        Q, mark = [], []
        for p in S:
            if r.random() < .5:
                a = r.sample([names[i] for i in common], 4)
                m = {a[0]: a[1], a[1]: a[0], a[2]: a[3], a[3]: a[2]}
                Q.append(swap(p, m)); mark.append(1)
            else:
                Q.append(p); mark.append(0)
        for (g, _), m in zip(fits([counts(p, ix) for p in Q], common), mark):
            planted += m; plain += 1 - m; hit += m and g > BAR; false += (not m) and g > BAR
    return dict(pages=len(S), changed=sum(g > BAR for g, _ in real), top=max(g for g, _ in real), found=hit / planted, false=false / plain,
                each=[(g, "%s and %s" % (names[t[0]], names[t[1]])) for g, t in real], kept=[i for i, p in enumerate(signs(P, voy)) if sum(len(l) for l in p) >= 300])


def lay(ws, sizes):
    out, i = [], 0
    for page in sizes:
        q = []
        for n in page:
            q.append(ws[i:i + n]); i += n
        if i > len(ws):
            break
        out.append(q)
    return out


def main():
    if sys.argv[1] == "--self-test":
        r = random.Random(2)
        nxt = {a: r.sample("abcdefghijkl", 4) for a in "abcdefghijkl"}
        ws = []
        for _ in range(6000):
            w = r.choice("abcdef")
            for _ in range(3):
                w += r.choice(nxt[w[-1]])
            ws.append(w)
        x = run(lay(ws, [[8] * 20] * 37), False)
        print({k: v for k, v in x.items() if k not in ("each", "kept")})
        assert x["changed"] == 0 and x["found"] > .9
        return
    rows, pages, sizes = [], [], {}
    for c in ("ZL", "IT"):
        for way in "AB":
            L = [l for l in T.copy(c) if T.CUR.get(l["page"]) == way]
            P, names = T.pages(L), list(collections.OrderedDict.fromkeys(l["page"] for l in L))
            if c == "ZL":
                sizes[way] = [[len(l) for l in p] for p in P]
            x = run(P, True)
            rows.append((f"Voynich {c}, way {way}", x))
            pages += [(c, way, names[i], g, t) for i, (g, t) in zip(x["kept"], x["each"])]
    F = sys.argv[1]
    for k, v in list(T.rem(F).items()) + list(T.ud(F).items()):
        ws = [w for p in v for l in p for w in l]
        for way in "AB":
            P = lay(ws, sizes[way])
            x = run(P, False) if len(P) > .6 * len(sizes[way]) else None
            if x:
                rows.append((f"{k}, laid out as way {way}", x))
    K = ("pages", "changed", "top", "found", "false")
    (ROOT / "meaning/page-key.tsv").write_text("# written by tools/page-key.py\ntext\tpages\tpages_that_fit_better_with_two_signs_traded\tbest_trade_bits\tplanted_found\tunplanted_flagged\n" + "".join(
        n + "\t" + "\t".join(f"{x[k]:.3g}" for k in K) + "\n" for n, x in rows), encoding="utf-8")
    (ROOT / "meaning/page-key-pages.tsv").write_text("# written by tools/page-key.py\ncopy\tway\tpage\tbits_gained_by_best_trade\tsigns_traded\n" + "".join(
        f"{a}\t{b}\t{c}\t{g:.1f}\t{t}\n" for a, b, c, g, t in pages), encoding="utf-8")
    for n, x in rows:
        print(n[:50].ljust(52), *(f"{x[k]:.3g}" for k in K))
    print(sorted(pages, key=lambda p: -p[3])[:15])


if __name__ == "__main__":
    main()
