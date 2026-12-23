"""The threes of words that come back in the Voynich: what they are, where they are, and whether pairs of words explain them. Development pages.

    python voynich/tools/threes.py FOLDER TEST     FOLDER as in texts_all.py; TEST: list where pairs languages

list       every three that comes back, with its places, into meaning/threes.tsv
where      by dialect, part, distance, place in the line, and with near-copies left out; beside quimqu's five fakes
pairs      are there more threes than the pairs in them give? Line ends are swapped after a shared word, which keeps every pair
languages  the same in real texts and other made texts
"""
import collections, concurrent.futures as cf, importlib, pathlib, random, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid, texts_all as T
I = importlib.import_module("ideas-thirteen")
B = importlib.import_module("best-fake")
F = sys.argv[1]
META = {r["page"]: r for r in grid.read_tsv(grid.HOLDOUT)}


def threes(P):
    c = collections.defaultdict(list)
    for i, p in enumerate(P):
        for k, l in enumerate(p):
            for j in range(len(l) - 2):
                c[tuple(l[j:j + 3])].append((i, k, j, len(l)))
    return {t: v for t, v in c.items() if len(v) > 1}


def total(P):
    return sum(map(len, threes(P).values()))


def swap_tails(P, r, group=None):
    """Lines change tails after a word they share, so every pair of neighbors stays. Within a group of pages (dialect and part)."""
    L = [(group[i] if group else 0, i, k, list(l)) for i, p in enumerate(P) for k, l in enumerate(p)]
    at = collections.defaultdict(list)
    for n, (g, _, _, l) in enumerate(L):
        for w in set(l):
            at[g, w].append(n)
    lines = [x[3] for x in L]
    keys = [k for k, v in at.items() if len(v) > 1]
    weight = [len(at[k]) for k in keys]
    for g, w in r.choices(keys, weights=weight, k=12 * len(lines)):
        a, b = r.sample(at[g, w], 2)
        if w in lines[a] and w in lines[b]:
            x = r.choice([i for i, y in enumerate(lines[a]) if y == w])
            y = r.choice([i for i, z in enumerate(lines[b]) if z == w])
            ta, tb = lines[a][x + 1:], lines[b][y + 1:]
            lines[a][x + 1:], lines[b][y + 1:] = tb, ta
            for u in tb:
                if a not in at[g, u]:
                    at[g, u].append(a)
            for u in ta:
                if b not in at[g, u]:
                    at[g, u].append(b)
    out = [[] for _ in P]
    for (g, i, k, _), l in zip(L, lines):
        out[i].append(l)
    return out


def voy(name):
    L = T.copy(name)
    return T.pages(L), list(collections.OrderedDict.fromkeys(l["page"] for l in L))


def list_():
    P, names = voy("ZL")
    c = collections.Counter(w for p in P for l in p for w in l)
    X = sorted(threes(P).items(), key=lambda t: (-len(t[1]), t[0]))
    rows = ["\t".join(("three", "times", "pages", "dialects", "sections", "hands", "places"))]
    for t, v in X:
        pg = [names[i] for i, *_ in v]
        rows.append("\t".join((" ".join(t), str(len(v)), str(len(set(pg))), "".join(sorted({META[p]["currier"] for p in pg})), "".join(sorted({META[p]["section"] for p in pg})), "".join(sorted({META[p]["hand"] for p in pg})), " ".join(f"{names[i]}/{k + 1}:{j + 1}of{n}" for i, k, j, n in v))))
    (grid.ROOT / "meaning/threes.tsv").write_text("# written by tools/threes.py; places are page/line of the running text:word of how many\n" + "\n".join(rows) + "\n", encoding="utf-8")
    print(len(X), "different threes,", total(P), "in all")
    for t, v in X:
        print("  ", " ".join(t).ljust(30), len(v), " ".join(f"{names[i]}/{k + 1}:{j + 1}" for i, k, j, n in v), "| word counts", *(c[w] for w in t))


def where_one(name):
    P = B.read(name)[0]
    order = list(collections.OrderedDict.fromkeys(l["page"] for l in T.copy("ZL")))
    X = threes(P)
    far = lambda gap: sum(len(v) for v in X.values() if max(a[0] for a in v) - min(a[0] for a in v) >= gap)
    alike = lambda t: any(I.off(a, b) <= 1 for a, b in ((t[0], t[1]), (t[1], t[2]), (t[0], t[2])))
    fours = collections.Counter(tuple(l[i:i + 4]) for p in P for l in p for i in range(len(l) - 3))
    return dict(all=total(P), types=len(X), three_or_more=sum(len(v) > 2 for v in X.values()), apart_1=far(1), apart_20=far(20), no_near_copies=sum(len(v) for t, v in X.items() if not alike(t)),
                near_copies=sum(len(v) for t, v in X.items() if alike(t)), fours=sum(v for v in fours.values() if v > 1), pairs=B.phrase(P, 2, 1)[0])


def where():
    B.compare("threes", where_one)


def pair_one(job):
    name, P, group = job
    r = random.Random(3)
    z = [total(swap_tails(P, r, group)) for _ in range(60)]
    m, hi = I.over(lambda Q: float(total(Q)), P, 40, key=lambda w: (w[0], w[-1]))[1:]
    return name, total(P), m, hi, st.mean(z), max(z), sum(v >= total(P) for v in z)


def show(jobs, n=8):
    with cf.ProcessPoolExecutor(n) as ex:
        R = list(ex.map(pair_one, jobs))
    for x in R:
        print(x[0][:44].ljust(46), f"{x[1]} | same ends on the page {x[2]:.0f}, highest {x[3]:.0f} | same pairs {x[4]:.0f}, highest {x[5]}, as many {x[6]} of 60 | times {x[1] / max(1, x[4]):.2f}")
    return R


def pairs():
    jobs = []
    for n in ("ZL", "IT", "RF"):
        P, names = voy(n)
        g = [(META[p]["currier"], META[p]["section"]) for p in names]
        jobs += [(n + ", inside each part", P, g), (n + ", inside each page", P, list(range(len(P))))]
    order = voy("ZL")[1]
    for n in B.NAMES:
        P = B.read(n)[0]
        jobs.append((n + ", inside each part", P, [(META[p]["currier"], META[p]["section"]) for p in order][:len(P)]))
    show(jobs)


def languages():
    jobs = [(k, P, None) for k, P in list(I.real_texts().items())[::3]]
    for k, (kind, p) in importlib.import_module("meaning").texts().items():
        if kind == "method":
            q = [l for x in p for l in x]
            jobs.append(("made: " + k, [q[i:i + 23] for i in range(0, len(q), 23)], None))
    R = show(jobs, 12)
    v = [x[1] / max(1, x[4]) for x in R if not x[0].startswith("made")]
    print("real texts, times what pairs give: middle", round(st.median(v), 2), "lowest", round(min(v), 2), "highest", round(max(v), 2))


if __name__ == "__main__":
    globals()[{"list": "list_"}.get(sys.argv[2], sys.argv[2])]()
