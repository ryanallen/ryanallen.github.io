"""Undo the spelling rules and look for a language underneath. If one is there, the same two words should start to share lines across the book
once spellings that only fit their neighbors are made equal. Every mix of eight changes, on the Voynich and on quimqu's five fakes.

    python voynich/tools/undo-rules.py FOLDER TEST      TEST: merge control check

merge     all 256 mixes: shared-line score (tools/best-fake.py, pairs) of the Voynich beside the fakes. Writes meaning/undo-rules.tsv
check     the best mix again on fresh splits of the book, change by change, and with the wrong words joined
control   real texts with the same kind of rules put on: does undoing them bring the score back?
"""
import collections, concurrent.futures as cf, importlib, itertools, pathlib, random, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid, texts_all as T
B = importlib.import_module("best-fake")
F = sys.argv[1]
STEPS = collections.OrderedDict([
    ("no q", lambda w: re.sub(r"^q(?=.)", "", w)),
    ("no first o", lambda w: re.sub(r"^(q?)o(?=..)", r"\1", w)),
    ("no first d s l y r", lambda w: re.sub(r"^[dslyr](?=..)", "", w)),
    ("sh is ch", lambda w: w.replace("sh", "ch")),
    ("one tall letter", lambda w: re.sub("[tpf]", "k", w)),
    ("one e", lambda w: re.sub("e+", "e", w)),
    ("one i, m is in", lambda w: re.sub("i+", "i", re.sub("m$", "in", w))),
    ("dy is y", lambda w: re.sub("dy$", "y", w)),
])


def apply(P, names):
    c = {}
    def f(w):
        if w not in c:
            x = w
            for n in STEPS:
                if n in names:
                    x = STEPS[n](x) or x
            c[w] = x
        return c[w]
    return [[[f(w) for w in l] for l in p] for p in P]


TEXTS = {"ZL": T.pages(T.copy("ZL")), "IT": T.pages(T.copy("IT")), **{n: B.read(n)[0] for n in B.NAMES[1:]}}


def one(job):
    n, names = job
    P = apply(TEXTS[n], names)
    return n, names, st.mean(B.replication(P, seed=s)[0] for s in (1, 2)), len({w for p in P for l in p for w in l})


def merge():
    mixes = [m for k in range(len(STEPS) + 1) for m in itertools.combinations(STEPS, k)]
    R = collections.defaultdict(dict)
    with cf.ProcessPoolExecutor(14) as ex:
        for n, m, x, k in ex.map(one, [(n, m) for m in mixes for n in TEXTS], chunksize=4):
            R[m][n] = (x, k)
    rows = []
    for m in mixes:
        f = [R[m][n][0] for n in B.NAMES[1:]]
        rows.append(dict(changes=", ".join(m) or "none", words=R[m]["ZL"][1], ZL=R[m]["ZL"][0], IT=R[m]["IT"][0], fakes=st.mean(f), fake_lowest=min(f), fake_highest=max(f)))
    rows.sort(key=lambda r: -(min(r["ZL"], r["IT"]) - r["fake_highest"]))
    head = "\t".join(rows[0])
    (grid.ROOT / "meaning/undo-rules.tsv").write_text("# written by tools/undo-rules.py merge\n" + head + "\n" + "\n".join("\t".join(f"{v:.4f}" if isinstance(v, float) else str(v) for v in r.values()) for r in rows) + "\n", encoding="utf-8")
    show = lambda r: print(f"  ZL {r['ZL']:+.3f} IT {r['IT']:+.3f} fakes {r['fakes']:+.3f} ({r['fake_lowest']:+.3f} to {r['fake_highest']:+.3f}) {r['words']} words |", r["changes"])
    print("none:"); show(next(r for r in rows if r["changes"] == "none"))
    print("best for the Voynich over the fakes:"); [show(r) for r in rows[:8]]
    print("highest ZL:"); [show(r) for r in sorted(rows, key=lambda r: -r["ZL"])[:5]]
    print("both copies above every fake:", sum(min(r["ZL"], r["IT"]) > r["fake_highest"] for r in rows), "of", len(rows), "| both below every fake:", sum(max(r["ZL"], r["IT"]) < r["fake_lowest"] for r in rows))


def ctl(job):
    name, P = job
    r = random.Random(2)
    ends = collections.Counter(w[-1] for p in P for l in p for w in l)
    big = {c: i % 3 for i, (c, _) in enumerate(ends.most_common())}
    def spell(w, before, start):
        pre = "xyz"[big[before]] if before else "v" if start else ""
        w = re.sub("[aeiou]$", lambda m: m.group() * r.choice((1, 1, 2)), w)
        return pre + w
    Q = [[[spell(w, l[i - 1][-1] if i else None, i == 0) for i, w in enumerate(l)] for l in p] for p in P]
    U = [[[re.sub(r"([aeiou])\1$", r"\1", w[1:]) for w in l] for l in p] for p in Q]
    return name, *(st.mean(B.replication(x, seed=s)[0] for s in (1, 2)) for x in (P, Q, U))


def control():
    shape = [[len(l) for l in p] for p in TEXTS["ZL"]]
    jobs = []
    for k, P in B.I.real_texts().items():
        if re.search("latin|ital|french|german|Latin|Hebrew|Arabic|Czech|Turkish|Middle|Uyghur|Coptic", k):
            q = B.layout([w for p in P for l in p for w in l], shape)
            if sum(len(l) for p in q for l in p) > 20000:
                jobs.append((k, q))
    with cf.ProcessPoolExecutor(12) as ex:
        for n, a, b, c in ex.map(ctl, jobs):
            print(n.ljust(30), f"plain {a:+.3f} | with rules put on {b:+.3f} | undone {c:+.3f}")


MIX = ("no q", "no first o", "sh is ch", "one tall letter")
PARTS = [(), ("no q",), ("no first o",), ("sh is ch",), ("one tall letter",), ("no q", "no first o"), ("no q", "no first o", "one tall letter"), MIX]


def luck(P, names, r):
    """Join as many words as the change does, but the wrong ones: each word that changes takes another changed word's result,
    swapped only among words about as common."""
    c = collections.Counter(w for p in P for l in p for w in l)
    Q = apply([[list(c)]], names)[0][0]
    to = dict(zip(c, Q))
    band = collections.defaultdict(list)
    for w in c:
        band[min(8, c[w].bit_length())].append(w)
    m = {}
    for v in band.values():
        x = [to[w] for w in v]
        r.shuffle(x)
        m.update(zip(v, x))
    return [[[m[w] for w in l] for l in p] for p in P]


def check_one(job):
    n, names, k = job
    P = TEXTS[n]
    Q = luck(P, names, random.Random(k)) if k else apply(P, names)
    return n, names, k, st.mean(B.replication(Q, seed=s)[0] for s in range(11, 11 + (3 if k else 12)))


def check():
    jobs = [(n, m, 0) for m in PARTS for n in TEXTS] + [(n, MIX, k) for n in TEXTS for k in range(1, 21)]
    with cf.ProcessPoolExecutor(14) as ex:
        R = {(n, m, k): x for n, m, k, x in ex.map(check_one, jobs, chunksize=2)}
    for m in PARTS:
        print((", ".join(m) or "none").ljust(48), " ".join(f"{n[-5:]} {R[n, m, 0]:+.3f}" for n in TEXTS))
    print("the wrong words joined instead, 20 times:")
    for n in TEXTS:
        v = [R[n, MIX, k] for k in range(1, 21)]
        print("  ", n.ljust(14), f"right {R[n, MIX, 0]:+.3f} | wrong {st.mean(v):+.3f}, highest {max(v):+.3f}")


if __name__ == "__main__":
    globals()[sys.argv[2]]()
