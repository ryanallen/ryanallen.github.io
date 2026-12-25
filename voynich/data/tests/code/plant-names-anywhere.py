"""The search of plant-names-key.py with the plant's name allowed to be any word of its page, and with letters that take turns.

    python -X utf8 voynich/tools/plant-names-anywhere.py          writes meaning/plant-names-anywhere.tsv

Any word: a page's words of four signs or more, each once. The made-up pages are pages of the Italian plant book (Marco Ponzi's reading,
its own plant names left out), as long as the Voynich page they stand for, with one real name of the plant put in once at a random place,
all of it in one made-up alphabet. Taking turns: only the top word, each letter written with either of two signs, picked at random.
"""
import importlib, multiprocessing as mp, pathlib, random, statistics as st, sys
from rapidfuzz.distance import Levenshtein as L
sys.path.insert(0, str(pathlib.Path(__file__).parent))
K = importlib.import_module("plant-names-key")
ROOT, ABC = K.ROOT, K.ABC


def close(m, words, names):
    best = 0.0
    for w in words:
        s = "".join([m[c] for c in w])
        for n in names:
            a, b = len(s), len(n)
            top = a if a > b else b
            if 1 - abs(a - b) / top > best:
                v = 1 - L.distance(s, n) / top
                if v > best:
                    best = v
    return best


def fit(job):
    pages, seed, starts = job
    r = random.Random(seed)
    signs = sorted({c for ws, _ in pages for w in ws for c in w})
    has = {c: [([w for w in ws if c in w], [w for w in ws if c not in w], n) for ws, n in pages] for c in signs}
    top = (-1, None)
    for _ in range(starts):
        m, moved = {c: r.choice(ABC) for c in signs}, True
        while moved:
            moved = False
            r.shuffle(signs)
            for c in signs:
                rest = [close(m, o, n) for _, o, n in has[c]]
                def total():
                    return sum(max(x, close(m, w, n)) ** 4 for x, (w, _, n) in zip(rest, has[c]))
                old, best = m[c], (total(), m[c])
                for a in ABC:
                    if a != old:
                        m[c] = a
                        t = total()
                        if t > best[0] + 1e-9:
                            best = (t, a)
                m[c] = best[1]
                moved |= best[1] != old
        s = sum(close(m, *p) ** 4 for p in pages)
        if s > top[0]:
            top = (s, dict(m))
    return st.mean(close(top[1], *p) for p in pages), top[1]


def new_page(job):
    pages, i, seed, starts = job
    _, m = fit(([p for k, p in enumerate(pages) if k != i], seed, starts))
    d = {c: m.get(c, "?") for w in pages[i][0] for c in w}
    own = close(d, *pages[i])
    return own > 0 and all(own > close(d, pages[i][0], n) for n in {p[1] for p in pages} if n != pages[i][1])


def trial(pool, pages, r, wrong, starts):
    jobs = [(pages, r.random(), starts)]
    for _ in range(wrong):
        n = [p[1] for p in pages]
        r.shuffle(n)
        jobs.append(([(p[0], x) for p, x in zip(pages, n)], r.random(), starts))
    F = pool.map_async(fit, jobs, chunksize=1)
    G = pool.map_async(new_page, [(pages, i, r.random(), starts) for i in range(len(pages))], chunksize=1)
    F = [x[0] for x in F.get()]
    return F[0], st.mean(F[1:]), sum(f >= F[0] for f in F[1:]), sum(G.get())


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    O, T = importlib.import_module("own-words"), importlib.import_module("texts_all")
    R, r, rows = K.real_pages(), random.Random(5), []
    whole = {}
    for l in T.copy("ZL"):
        whole.setdefault(l["page"], []).extend(l["w"])
    book = [[w.replace("w", "vv").replace("k", "c").replace("y", "i").replace("j", "i") for w in c[2:] if set(w) <= set(ABC + "wkyj")] for c in O.alchemical() if len(c) > 2]
    code = lambda ws, table: sorted({tuple(r.choice(table[c]) for c in w) for w in ws if len(w) > 3})

    def alphabet(n):
        s = r.sample([chr(200 + i) for i in range(200)], n * len(ABC))
        return {c: s[i * n:i * n + n] for i, c in enumerate(ABC)}

    with mp.Pool(20) as pool:
        def put(*q):
            rows.append(q)
            print(*q, sep=" | ", flush=True)

        for label, wrong in (("every plant named right", 0), ("a third of the plants named wrong", 1 / 3)):
            for kind in ("turns", "anywhere"):
                G, tries, fakes = [], 4 if kind == "turns" else 3, 19
                for _ in range(tries):
                    table, bad, pages = alphabet(2 if kind == "turns" else 1), set(r.sample(range(len(R)), round(wrong * len(R)))), []
                    text = [w for c in r.sample(book, len(book)) for w in c]
                    for i, (p, _, _, n) in enumerate(R):
                        true = r.choice(r.choice([x[3] for x in R if x[3] != n]) if i in bad else n)
                        k = len(whole[p])
                        ws, text = text[:k], text[k:] + text[:k]
                        pages.append((code([true] if kind == "turns" else ws + [true], table), n))
                    G.append(trial(pool, pages, r, fakes, 6 if kind == "turns" else 14))
                put("Made-up pages, " + ("two signs taking turns for each letter, the name at the top, " if kind == "turns" else "the name anywhere on the page, ") + label, len(R),
                    *(round(st.mean(g[k] for g in G), 2) for k in (0, 1)), f"{sum(g[2] for g in G)} of {fakes * tries}", f"{sum(g[3] for g in G)} of {tries * len(R)}")
        V = [(sorted({s for w in whole[p] if len(s := K.split(w)) > 3}), n) for p, _, _, n in R]
        g = trial(pool, V, r, 59, 14)
        put("The Voynich, the name anywhere on the page", len(R), round(g[0], 2), round(g[1], 2), f"{g[2]} of 59", f"{g[3]} of {len(R)}")
    with open(ROOT / "meaning/plant-names-anywhere.tsv", "w", encoding="utf-8", newline="\n") as o:
        o.write("# written by tools/plant-names-anywhere.py\ntext\tpages\tfit\tfit with the plants on the wrong pages\twrong pages that fit as well\tnew pages read right\n")
        for q in rows:
            o.write("\t".join(map(str, q)) + "\n")


if __name__ == "__main__":
    main()
