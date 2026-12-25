"""If the word at the top of a plant page is the plant's name, do any letter values turn those words into names, and do they work on a
page they weren't made from?

    python -X utf8 voynich/tools/plant-names-key.py          writes meaning/plant-names-key.tsv

The owner's idea, 24 December 2026: an Italian plant book of 1400-1450 gives the plant's name at the top of its page, so take the name
from the same place here, work out the letters from it, and try them on the other plant pages. Plants: the working plant pages of
plants/plants.tsv with a plant named secure, likely or possible. Names: Latin, German, Italian, French and English names of the time,
from anchors.py and the list below, gathered from general knowledge, not from one dictionary.

Each Voynich letter (ch, sh, iin and the like as one) gets one letter of our alphabet; several may share one. The search changes one value
at a time, from many random starts, to bring each page's word as close as it can to one of its plant's names. Two measures:
    fit        how close the words come (1 is every word a name), beside the same search with the plants dealt out to the wrong pages
    new page   the values are made without one page and read its word: is its own plant the closest of all the plants?
Then three harder codes, each with its own made-up pages: names with the vowels left out (a first vowel stays), names cut to their first
four letters, and letters that can stand for one letter or for a consonant and a vowel together.
To see if the search can work at all, the same is done with made-up pages: a real name of each plant written in made-up letters, with
none, a third or two thirds of the plants named wrong.
"""
import collections, importlib, multiprocessing as mp, pathlib, random, re, statistics as st, sys
from rapidfuzz.distance import Levenshtein as L
sys.path.insert(0, str(pathlib.Path(__file__).parent))
ROOT = pathlib.Path(__file__).resolve().parents[1]
ABC = "abcdefghilmnopqrstuvxz"
PAIRS = list(ABC) + [c + v for c in "bcdfglmnprstvz" for v in "aeiou"]
CODES = {"plain": (list, ABC), "with the vowels left out": (lambda n: [n[0] + "".join(c for c in n[1:] if c not in "aeiou")], ABC),
         "cut to four letters": (lambda n: [n[:4]], ABC), "with a letter or a syllable to a sign": (lambda n: [n], PAIRS)}
UNITS = ["cth", "ckh", "cph", "cfh", "iiin", "iin", "in", "ch", "sh", "ee"]
MORE = {
    "deadly nightshade": "belladonna solatrum morella dolwurz strignum tollkraut solatro",
    "monkshood": "aconitum napellus eisenhut wolfwurz aconito luparia",
    "lungwort": "pulmonaria lungenkraut lungwurz polmonaria pulmonaire",
    "chicory": "cichorium cicorea solsequium wegwarte sponsasolis cicoria intubus radicchio",
    "banana": "musa muse pomumparadisi",
    "viper's grass or bistort": "bistorta serpentaria scorzonera naterwurz dracontea viperina",
    "rupturewort": "herniaria erniaria bruchkraut herniola milligrana",
    "tarragon": "dracunculus dragoncello tarcon estragon draco dragantea",
    "meadowsweet": "ulmaria reginaprati olmaria geissbart",
    "bladder campion": "silene been behen gliedweich polemonia",
    "sundew": "drosera rossolis rosasolis sonnentau rorella",
    "sunflower": "helianthus heliotropium solsequium girasole sonnenblume",
}


def split(w):
    out, i = [], 0
    while i < len(w):
        rare = re.match(r"@\d+", w[i:])
        u = rare[0] if rare else next((u for u in UNITS if w.startswith(u, i)), w[i])
        out.append(u)
        i += len(u)
    return tuple(out)


def close(m, words, names):
    best = 0
    for w in words:
        s = "".join(m[c] for c in w)
        for n in names:
            v = 1 - L.distance(s, n) / max(len(s), len(n))
            if v > best:
                best = v
    return best


def fit(job):
    """The best letter values for these pages: (score, values)"""
    pages, seed, starts, values = job
    r = random.Random(seed)
    signs = sorted({c for ws, _ in pages for w in ws for c in w})
    on = {c: [i for i, (ws, _) in enumerate(pages) if any(c in w for w in ws)] for c in signs}
    top = (-1, None)
    for _ in range(starts):
        m = {c: r.choice(values) for c in signs}
        S = [close(m, *p) ** 2 for p in pages]
        moved = True
        while moved:
            moved = False
            r.shuffle(signs)
            for c in signs:
                old, base = m[c], sum(S[i] for i in on[c])
                pick = (base, old, None)
                for a in values:
                    if a != old:
                        m[c] = a
                        T = [close(m, *pages[i]) ** 2 for i in on[c]]
                        if sum(T) > pick[0] + 1e-9:
                            pick = (sum(T), a, T)
                m[c] = pick[1]
                if pick[2]:
                    moved = True
                    for i, t in zip(on[c], pick[2]):
                        S[i] = t
        if sum(S) > top[0]:
            top = (sum(S), dict(m))
    return st.mean(close(top[1], *p) for p in pages), top[1]


def new_page(job):
    pages, i, seed, starts, values = job
    _, m = fit(([p for k, p in enumerate(pages) if k != i], seed, starts, values))
    m = collections.defaultdict(lambda: "?", m)
    names = {tuple(n) for _, n in pages}
    own = close(m, pages[i][0], pages[i][1])
    return own > 0 and all(own > close(m, pages[i][0], n) for n in names if n != tuple(pages[i][1]))


def trial(pool, pages, r, wrong, starts, values=ABC):
    """fit, the same with plants on the wrong pages, how many of those fit as well, new pages read right"""
    jobs = [(pages, r.random(), starts, values)]
    for _ in range(wrong):
        n = [p[1] for p in pages]
        r.shuffle(n)
        jobs.append(([(p[0], x) for p, x in zip(pages, n)], r.random(), starts, values))
    F = [x[0] for x in pool.map(fit, jobs, chunksize=1)]
    new = sum(pool.map(new_page, [(pages, i, r.random(), starts, values) for i in range(len(pages))], chunksize=1))
    return F[0], st.mean(F[1:]), sum(f >= F[0] for f in F[1:]), new


def real_pages():
    T, A = importlib.import_module("texts_all"), importlib.import_module("anchors")
    N = {k: (v.split() if isinstance(v, str) else list(v)) for k, v in {**A.PLANT_NAMES, **MORE}.items()}
    P = [l.split("\t") for l in (ROOT / "plants/plants.tsv").read_text(encoding="utf-8").splitlines() if not l.startswith("#")]
    q = P[0]
    first, lead = {}, {}
    for l in T.copy("ZL"):
        first.setdefault(l["page"], l["w"])
    out = []
    for p in P[1:]:
        v = dict(zip(q, p))
        if v["verdict"] in ("secure", "likely", "possible") and v["page"] in first:
            k = next((k for k in N if v["plant"].startswith(k)), None)
            assert k, v["plant"]
            names = tuple(sorted({T.norm(n) .replace("w", "vv").replace("k", "c").replace("y", "i").replace("j", "i") for n in N[k]}))
            out.append((v["page"], v["verdict"], first[v["page"]], names))
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    assert split("o@167chal") == ("o", "@167", "ch", "a", "l")
    assert split("cthodaiin") == ("cth", "o", "d", "a", "iin") and close({"x": "a", "y": "b"}, [("x", "y")], ["ab"]) == 1
    R, r = real_pages(), random.Random(12)
    print(len(R), "pages:", [(p, w[:2], n[:3]) for p, _, w, n in R])
    strip = lambda w: w[1:] if w[0] in "ptkf" and len(w) > 4 else w
    ways = [("the first word", lambda w: w[:1]), ("the first word, its tall first letter left off", lambda w: [strip(w[0])]),
            ("the first or the second word", lambda w: w[:2]), ("any word of the first line", lambda w: [x for x in w if len(x) > 3])]
    rows = []
    with mp.Pool(20) as pool:
        def put(*q):
            rows.append(q)
            print(*q, sep=" | ", flush=True)
        for label, wrong in (("every plant named right", 0), ("a third of the plants named wrong", 1 / 3), ("two thirds named wrong", 2 / 3)):
            G = []
            for _ in range(6):
                code = dict(zip(ABC, r.sample([chr(200 + i) for i in range(40)], len(ABC))))
                bad = set(r.sample(range(len(R)), round(wrong * len(R))))
                pages = []
                for i, (_, _, _, n) in enumerate(R):
                    true = r.choice(r.choice([x[3] for x in R if x[3] != n]) if i in bad else n)
                    pages.append(([tuple(code.get(c, "?") for c in true)], n))
                G.append(trial(pool, pages, r, 19, 6))
            put("Made-up pages, " + label, len(R), *(round(st.mean(g[k] for g in G), 2) for k in (0, 1)), f"{sum(g[2] for g in G)} of {19 * 6}", f"{sum(g[3] for g in G)} of {6 * len(R)}")
        for label, f in ways:
            pages = [([split(w) for w in f(w)], n) for _, _, w, n in R]
            g = trial(pool, pages, r, 99, 6)
            put("The Voynich, " + label, len(R), round(g[0], 2), round(g[1], 2), f"{g[2]} of 99", f"{g[3]} of {len(R)}")
        for code, (short, values) in list(CODES.items())[1:]:
            Q = [(p, v, w, tuple(sorted({x for n in N for x in short(n) if len(x) > 2}))) for p, v, w, N in R]
            for label, wrong in (("every plant named right", 0), ("a third of the plants named wrong", 1 / 3)):
                G = []
                for _ in range(4):
                    signs = iter(r.sample([chr(200 + i) for i in range(300)], 120))
                    table, bad, pages = {}, set(r.sample(range(len(Q)), round(wrong * len(Q)))), []
                    for i, (_, _, _, n) in enumerate(Q):
                        true, out, k = r.choice(r.choice([x[3] for x in Q if x[3] != n]) if i in bad else n), [], 0
                        while k < len(true):
                            u = true[k:k + 2] if true[k:k + 2] in values and len(true[k:k + 2]) == 2 else true[k]
                            out.append(table.setdefault(u, None) or table.update({u: next(signs)}) or table[u])
                            k += len(u)
                        pages.append(([tuple(out)], n))
                    G.append(trial(pool, pages, r, 19, 4, values))
                put(f"Made-up pages {code}, {label}", len(Q), *(round(st.mean(g[k] for g in G), 2) for k in (0, 1)), f"{sum(g[2] for g in G)} of {19 * 4}", f"{sum(g[3] for g in G)} of {4 * len(Q)}")
            for label, f in ways[:3]:
                g = trial(pool, [([split(w) for w in f(w)], n) for _, _, w, n in Q], r, 59, 4, values)
                put(f"The Voynich, {label}, names {code}", len(Q), round(g[0], 2), round(g[1], 2), f"{g[2]} of 59", f"{g[3]} of {len(Q)}")
    with open(ROOT / "meaning/plant-names-key.tsv", "w", encoding="utf-8", newline="\n") as o:
        o.write("# written by tools/plant-names-key.py\ntext\tpages\tfit\tfit with the plants on the wrong pages\twrong pages that fit as well\tnew pages read right\n")
        for q in rows:
            o.write("\t".join(map(str, q)) + "\n")


if __name__ == "__main__":
    main()
