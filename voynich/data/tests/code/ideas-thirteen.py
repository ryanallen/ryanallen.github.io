"""The number tests from the ticket's list of thirteen new ideas, 22 December 2026. Development pages only.

    python voynich/tools/ideas-thirteen.py FOLDER TEST     FOLDER as in texts_all.py; TEST: parts rare front ends pages reach phrases above names old

parts    which part of a word matches its neighbor in length: start, middle or end
rare     do rare words sit near rare words, and is the long-word pattern left once how common a word is has been taken out
front    is the first word of a line, or of a paragraph, an ordinary word with a letter on the front
ends     which ending gets rarer at the line end as m gets commoner, stem by stem
pages    do a word and the same word with q keep to the same pages
reach    does the word two back, or the word after, also decide q
phrases  do pairs and threes of words come back more than swapping words with the same first and last letter gives
above    are look-alikes straight above each other more than elsewhere in the line above
names    do names beside a drawing turn up in the text of their own page
parts2   the same as parts, with the first and last letters of both words held fixed
parts5   what the leftover is made of
parts4   what is left of the long-word pattern in real languages
parts3   the same with place in the line held fixed too
front3   how many first words are a known word with a letter in front, out of all of them
front2   does the letter on the front keep a line from starting like the line above
ends2    how much of each stem match for m is as good as it could be
pages2   the q partner test inside each part of the book, and in the copying program
phrase2  repeated pairs and threes with the highest of 200 chance runs
above2   the look-alike test with the first and last word of every line left out
old      joining rule, added first letters and look-alikes in old languages
"""
import collections, concurrent.futures as cf, functools, importlib, math, pathlib, random, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid, texts_all as T
J, W, FL = (importlib.import_module(n) for n in ("joins", "long-words-why", "filler"))
F = sys.argv[1]
off = functools.lru_cache(None)(W.LW.off)
from collections.abc import Mapping


class WorkingCopies(Mapping):
    """Load just the copy a test requests."""
    names = ("ZL", "IT", "RF")

    def __iter__(self):
        return iter(self.names)

    def __len__(self):
        return len(self.names)

    def __getitem__(self, name):
        if name not in self.names:
            raise KeyError(name)
        return self.load(name)

    @staticmethod
    @functools.lru_cache(None)
    def load(name):
        return T.pages(T.copy(name))


VOY = WorkingCopies()
flat = lambda P: [w for p in P for l in p for w in l]


def shuffle_page(p, r, key=None):
    """Words of a page changed places; with key, only among words with the same key."""
    g = collections.defaultdict(list)
    key = key or (lambda w: 0)
    for l in p:
        for w in l:
            g[key(w)].append(w)
    for v in g.values():
        r.shuffle(v)
    return [[g[key(w)].pop() for w in l] for l in p]


def adjacent(P):
    return [(a, b) for p in P for l in p for a, b in zip(l, l[1:])]


def over(f, P, n=30, key=None, seed=1):
    r = random.Random(seed)
    z = [f([shuffle_page(p, r, key) for p in P]) for _ in range(n)]
    return f(P), st.mean(z), max(z)


def real_texts():
    out = dict(T.ud(F))
    out.update(T.bible(F))
    out.update({k: [p[i:i + 23] for q in [[l for x in v for l in x]] for p in [q] for i in range(0, len(p), 23)] for k, (kind, v) in importlib.import_module("meaning").texts().items() if kind == "language"})
    return out


def pool(f, texts):
    with cf.ProcessPoolExecutor(12) as ex:
        return dict(zip(texts, ex.map(f, texts.values())))


def table(name, voy, real, k=0, show=5):
    v = {n: x for n, x in real.items() if x is not None}
    q = sorted(v.items(), key=lambda t: -t[1][k])
    print(name)
    for n, x in voy.items():
        print("   Voynich", n, " ".join(f"{y:.3f}" for y in x), "| real texts higher:", sum(y[1][k] > x[k] for y in q), "of", len(q))
    print("   middle", round(st.median(x[k] for x in v.values()), 3), "| highest", "; ".join(f"{n[:26]} " + " ".join(f"{y:.3f}" for y in x) for n, x in q[:show]))


@functools.lru_cache(None)
def split(w):
    """Start: letters before the first of ch, sh, a tall letter or e. End: from the last a, or a final y, o, s, l, r, d run."""
    m = re.match(r"([qodylrsa]*?)((?:ch|sh|c[tkpf]h|[tkpf]|e).*?)?((?:a[iln rm]*|o[rl]|d?y|[ylrsodmng])?)$", w)
    return tuple(len(x or "") for x in m.groups()) if m else (0, len(w), 0)


def parts():
    names = ("start", "middle", "end")
    for n, P in VOY.items():
        print(n)
        for i in range(3):
            row = []
            for j in range(3):
                f = lambda Q: W.cor([(split(a)[i], split(b)[j]) for a, b in adjacent(Q) if off(a, b) > 1])
                x, m, hi = over(f, P, 20)
                row.append(f"next {names[j]} {x - m:+.3f}{'*' if x > hi else ' '}")
            print("  ", names[i].ljust(7), " ".join(row))


def rare_one(P):
    c = collections.Counter(flat(P))
    lf = {w: math.log(k) for w, k in c.items()}
    g = collections.defaultdict(list)
    for w in c:
        g[min(int(lf[w] * 2), 9)].append((len(w), c[w]))
    mean = {k: sum(a * b for a, b in v) / sum(b for _, b in v) for k, v in g.items()}
    left = {w: len(w) - mean[min(int(lf[w] * 2), 9)] for w in c}
    out = []
    for f in (lf.get, len, left.get):
        s = lambda Q: W.cor([(f(a), f(b)) for a, b in adjacent(Q) if off(a, b) > 1])
        x, m, hi = over(s, P, 10)
        out.append(x - m)
    return out


def rare():
    real = pool(rare_one, real_texts())
    v = {n: rare_one(P) for n, P in VOY.items()}
    for k, t in enumerate(("how common", "length", "length with how common taken out")):
        table(t + " (all three numbers shown)", v, real, k)


def front_rate(first, middle, whole):
    """Share of words, four letters or more and found nowhere else, that are an ordinary word once the first letter is off."""
    a = lambda ws, same: [w for w in ws if len(w) > 3 and whole[w] - same.count(w) == 0]
    n = lambda ws, same: (lambda q: (sum(whole[w[1:]] >= 2 for w in q), len(q), len([w for w in ws if len(w) > 3])))(a(ws, same))
    return n(first, first), n(middle, middle)


def front_text(P, pick):
    first, mid, whole = [], [], collections.Counter()
    for p in P:
        for i, l in enumerate(p):
            if pick(p, i) and len(l) > 3:
                first.append(l[0])
                mid.append(l[2])
            for k, w in enumerate(l):
                if k:
                    whole[w] += 1
    fw = [w for w in first if len(w) > 3]
    new = [w for w in fw if whole[w] == 0]
    mw = [w for w in mid if len(w) > 3]
    newm = [w for w in mw if whole[w] - 1 == 0]
    if len(new) < 25 or len(newm) < 25:
        return None
    s = lambda q: sum(whole[w[1:]] >= 2 for w in q) / len(q)
    return [s(new) - s(newm), s(new), s(newm), len(new) / len(fw), len(newm) / len(mw)]


def front():
    real = {k: front_text(P, lambda p, i: True) for k, P in T.rem(F).items()}
    table("line starts: extra share with a letter on the front | first words, third words | share new: first, third", {n: front_text(P, lambda p, i: i > 0) for n, P in VOY.items()}, real)
    for n in ("ZL", "IT", "RF"):
        L = T.copy(n)
        whole = collections.Counter(w for l in L for w in l["w"][1:])
        for name, q in (("paragraph starts", [l["w"][0] for l in L if l["start"]]), ("other line starts", [l["w"][0] for l in L if not l["start"]]), ("third words", [l["w"][2] for l in L if len(l["w"]) > 3])):
            q = [w for w in q if len(w) > 3]
            if not q:
                continue
            new = [w for w in q if whole[w] - (name == "third words") <= 0]
            hit = [w for w in new if whole[w[1:]] >= 2]
            c, h = collections.Counter(w[0] for w in new), collections.Counter(w[0] for w in hit)
            print("  ", n, name.ljust(18), len(q), "words,", f"{len(new) / len(q):.0%} found nowhere else; of those {len(hit) / len(new):.0%} are a known word with a letter in front:", " ".join(f"{a} {h[a]}/{k}" for a, k in c.most_common(7)))


ENDS = ("aiin", "ain", "am", "ar", "al", "or", "ol", "om", "dy", "ey", "y", "s", "r", "l", "m", "n", "d", "o")


def ends():
    for n in ("ZL", "IT", "RF"):
        L = [l["w"] for l in T.copy(n) if len(l["w"]) > 4]
        last, mid = [l[-1] for l in L], [w for l in L for w in l[1:-2]]
        def se(w):
            e = next((e for e in ENDS if w.endswith(e) and len(w) > len(e)), "")
            return (w[:-len(e)] if e else w), e
        a, b = collections.Counter(se(w)[1] for w in last), collections.Counter(se(w)[1] for w in mid)
        print(n, len(last), "last words. Ending: share at the line end, share in the middle")
        print("   ", " ".join(f"{e or '-'} {a[e] / len(last):.1%}/{b[e] / len(mid):.1%}" for e in ("",) + ENDS if a[e] + b[e] > 40))
        for m in ("am", "m", "om"):
            sm = collections.Counter(s for s, e in map(se, last) if e == m)
            if sum(sm.values()) < 25:
                continue
            res = []
            for e in ENDS:
                if e == m:
                    continue
                so = collections.Counter(s for s, x in map(se, mid) if x == e)
                N = sum(so.values())
                if N < 60:
                    continue
                res.append((sum(min(sm[s] / sum(sm.values()), so[s] / N) for s in sm), e))
            print("    stems before", m, "(", sum(sm.values()), ") overlap most with stems before:", " ".join(f"{e} {x:.2f}" for x, e in sorted(res, reverse=True)[:6]))


def partner(P, add):
    """Where does w's own partner (add + w) rank among words about as common, by how alike their pages are? 0.5 is chance."""
    V = collections.defaultdict(collections.Counter)
    for i, p in enumerate(P):
        for l in p:
            for w in l:
                V[w][i] += 1
    n = {w: sum(c.values()) for w, c in V.items()}
    size = [sum(map(len, p)) for p in P]
    N = sum(size)
    def like(a, b):
        A, B = V[a], V[b]
        return sum(A[i] * B[i] / size[i] for i in A if i in B) * N / (n[a] * n[b])
    out = []
    for w in n:
        q = add + w
        if n[w] >= 10 and n.get(q, 0) >= 10:
            s = [x for x in n if x not in (w, q) and .6 <= n[x] / n[q] <= 1.67]
            if len(s) > 9:
                x = like(w, q)
                out.append(sum(like(w, y) < x for y in s) / len(s))
    return out


def pages():
    for n, P in VOY.items():
        for who in ("all", "A", "B"):
            L = [l for l in T.copy(n) if who == "all" or T.CUR[l["page"]] == who]
            Q = T.pages(L)
            print(n, who, " ".join(f"{c}: {st.mean(v):.2f} ({len(v)})" for c in ("q", "o", "d", "l", "s", "y", "ch", "sh") for v in [partner(Q, c)] if len(v) > 4))
    res = []
    for k, P in real_texts().items():
        first = collections.Counter(w[0] for w in flat(P))
        for c in first:
            v = partner(P, c)
            if len(v) >= 15:
                res.append((st.mean(v), k, c, len(v)))
    print("real texts with an added first letter on 15 words or more:", "; ".join(f"{k[:22]} {c} {x:.2f} ({m})" for x, k, c, m in sorted(res, reverse=True)))


def held(P, far):
    """Bits the far word gives about q, with the word and the ending of the word before held fixed."""
    A = [(l[i - 2][-1] if i > 1 else "", l[i - 1][-1], l[i], l[i + 1][0] if i + 1 < len(l) else "") for p in P for l in p for i in range(1, len(l))]
    n = collections.Counter(w for _, _, w, _ in A)
    both = {w for w in n if n[w] >= 10 and n.get("q" + w, 0) >= 10}
    g = collections.defaultdict(list)
    for two, one, w, nxt in A:
        x = two if far == "two back" else nxt
        if x and (w in both or w[:1] == "q" and w[1:] in both):
            g[(w if w in both else w[1:]), one].append((x, w not in both))
    r = random.Random(3)
    N = sum(map(len, g.values()))
    f = lambda s: sum(len(v) / N * J.mi(list(zip([a for a, _ in v], r.sample([b for _, b in v], len(v)) if s else [b for _, b in v]))) for v in g.values())
    z = [f(1) for _ in range(200)]
    return N, f(0) - st.mean(z), max(z) - st.mean(z)


def reach():
    for n, P in VOY.items():
        for far in ("two back", "next word"):
            print(n, far, "%d places, %.4f bits, chance up to %.4f" % held(P, far))


def phrase_one(P):
    P = P[:]
    def count(k):
        def f(Q):
            c = collections.Counter(tuple(l[i:i + k]) for p in Q for l in p for i in range(len(l) - k + 1))
            return sum(v for v in c.values() if v > 1) / max(1, sum(c.values()))
        return f
    out = []
    for k in (2, 3):
        x, m, hi = over(count(k), P, 20, key=lambda w: (w[0], w[-1]))
        out += [x / m if m else float("nan"), x, m]
    return out


def phrases():
    real = pool(phrase_one, real_texts())
    v = {n: phrase_one(P) for n, P in VOY.items()}
    M = importlib.import_module("meaning")
    for k, (kind, p) in M.texts().items():
        if kind == "method":
            q = [l for x in p for l in x]
            v["not Voynich: " + k] = phrase_one([q[i:i + 23] for i in range(0, len(q), 23)])
    table("pairs: times chance, share repeated, share by chance | threes: the same", v, real, 0)
    q = sorted((x[0], n) for n, x in real.items())
    print("   lowest", "; ".join(f"{n[:26]} {x:.2f}" for x, n in q[:8]))
    q = sorted((x[3], n) for n, x in real.items() if x[3] == x[3])
    print("   threes: lowest", "; ".join(f"{n[:26]} {x:.2f}" for x, n in q[:6]), "| middle", round(st.median(x for x, _ in q), 2))


def above_one(P):
    r = random.Random(6)
    def f(order):
        c = collections.Counter()
        for p in P:
            for a, b in zip(p, p[1:]):
                a = order(a)
                xa, x = [], 0
                for w in a:
                    xa.append(x + len(w) / 2)
                    x += len(w) + 1
                x = 0
                for w in b:
                    if len(w) > 3:
                        for u, xx in zip(a, xa):
                            if len(u) > 3 and FL.near(u, w):
                                c[min(int(abs(xx - x - len(w) / 2) // 5), 4)] += 1
                    x += len(w) + 1
        return c
    x = f(lambda a: a)
    z = [f(lambda a: r.sample(a, len(a))) for _ in range(40)]
    if sum(x.values()) < 60:
        return None
    m = [st.mean(q[i] for q in z) or 1 for i in range(3)]
    return [x[0] / m[0], x[1] / m[1], x[2] / m[2], x[0], m[0], max(q[0] for q in z)]


def above():
    real = pool(above_one, T.rem(F))
    v = {n: above_one(P) for n, P in VOY.items()}
    for k, (kind, p) in importlib.import_module("meaning").texts().items():
        if kind == "method":
            q = [l for x in p for l in x]
            s = above_one([q[i:i + 23] for i in range(0, len(q), 23)])
            if s:
                v["not Voynich: " + k] = s
    table("look-alikes straight above (0 to 4 letters off), 5 to 9, 10 to 14: times chance | count, chance, highest chance", v, real)


def names():
    L = grid.read_voynich()
    text = collections.defaultdict(collections.Counter)
    lab = collections.defaultdict(set)
    sec = {}
    for l in L:
        w = grid.words_of(l["body"], False)
        sec[l["page"]] = l["section"]
        if l["unit"] == "P" and not l["sequence"]:
            text[l["page"]].update(w)
        elif l["unit"] == "L":
            lab[l["page"]] |= {x for x in w if len(x) > 3}
    r = random.Random(9)
    for near in (False, True):
        for s in ["all"] + sorted(set(sec.values())):
            P = [p for p in lab if lab[p] and sum(text[p].values()) > 20 and (s == "all" or sec[p] == s)]
            if len(P) < 4:
                continue
            hit = {(a, b): sum(any(FL.near(x, y) or x == y for y in text[b]) if near else x in text[b] for x in lab[a]) for a in P for b in P if sec[a] == sec[b]}
            f = lambda m: sum(hit[a, m[a]] for a in P)
            z = []
            for _ in range(500):
                m = {}
                for k in set(sec[p] for p in P):
                    q = [p for p in P if sec[p] == k]
                    m.update(zip(q, r.sample(q, len(q))))
                z.append(f(m))
            x = f({p: p for p in P})
            print("same or one letter off" if near else "same word", s, len(P), "pages", sum(len(lab[p]) for p in P), "names,", x, "found on their own page, other pages of that part", round(st.mean(z), 1), "| as many:", sum(v >= x for v in z), "of 500")


def old_one(P):
    r = random.Random(2)
    I = [(a[-1], b[0]) for a, b in adjacent(P)][:8000]
    ws = flat(P)
    n = collections.Counter(ws)
    best = max(((sum(n[w] >= 10 and n.get(c + w, 0) >= 10 for w in n), c) for c in {w[0] for w in n}), default=(0, ""))
    c = FL.copies(P)
    return [J.tie(I, r), len(ws), best[0], best[1]] + list(c)[:2]


def old():
    real = pool(old_one, T.ud(F))
    v = {n: old_one(P) for n, P in VOY.items()}
    print("text, words, joining rule in bits, words with and without an added first letter, look-alikes nearby, the same mixed up")
    for k, x in list(v.items()) + sorted(real.items(), key=lambda t: -t[1][0]):
        print("  ", k.ljust(24), x[1], f"{x[0]:.3f}", f"{x[3]}- {x[2]}".ljust(8), f"{x[4]:.1%} {x[5]:.1%}")


def parts2():
    names = ("start", "middle", "end")
    for n, P in VOY.items():
        for i, j in ((1, 0), (1, 1), (2, 1)):
            f = lambda Q: W.cor([(split(a)[i], split(b)[j]) for a, b in adjacent(Q) if off(a, b) > 1])
            x, m, hi = over(f, P, 60, key=lambda w: (w[0], w[-1]))
            print(n, names[i], "with next", names[j], f"{x:+.3f} chance {m:+.3f} highest {hi:+.3f}")
        f = lambda Q: W.cor([(len(a), len(b)) for a, b in adjacent(Q) if off(a, b) > 1])
        x, m, hi = over(f, P, 60, key=lambda w: (w[0], w[-1]))
        print(n, "whole length", f"{x:+.3f} chance {m:+.3f} highest {hi:+.3f}")


def front2():
    r = random.Random(5)
    for n in VOY:
        L = T.copy(n)
        whole = collections.Counter(w for l in L for w in l["w"][1:])
        X = []
        for a, b in zip(L, L[1:]):
            w = b["w"][0]
            if a["page"] == b["page"] and not b["start"] and len(w) > 3 and not whole[w] and whole[w[1:]] >= 2:
                X.append((a["page"], a["w"][0][0], w[1], w[0]))
        g = collections.defaultdict(list)
        for p, up, bare, add in X:
            g[p].append((up, bare, add))
        def f(k, s):
            t = 0
            for v in g.values():
                u = [x[0] for x in v]
                if s:
                    r.shuffle(u)
                t += sum(a == x[k] for a, x in zip(u, v))
            return t
        for k, nm in ((1, "letter it would start with bare"), (2, "added letter")):
            z = [f(k, 1) for _ in range(500)]
            x = f(k, 0)
            print(n, len(X), "added starts;", nm, "same as the letter above:", x, "chance", round(st.mean(z), 1), "as many", sum(v >= x for v in z), "as few", sum(v <= x for v in z), "of 500")


def ends2():
    r = random.Random(4)
    for n in VOY:
        L = [l["w"] for l in T.copy(n) if len(l["w"]) > 4]
        G = collections.defaultdict(list)
        for l in L:
            for w in l[1:-2]:
                e = next((e for e in ENDS if w.endswith(e) and len(w) > len(e)), "")
                G[e].append(w[:-len(e)] if e else w)
        for m, C in (("am", ("ar", "al", "aiin", "ain")), ("m", ("r", "l"))):
            q = [l[-1][:-len(m)] for l in L if l[-1].endswith(m) and len(l[-1]) > len(m) and not (m == "m" and l[-1].endswith(("am", "om")))]
            for e in C:
                A = G[e]
                ov = lambda a, b: sum(min(x / len(a), collections.Counter(b)[s] / len(b)) for s, x in collections.Counter(a).items())
                if len(A) < 2 * len(q):
                    k = len(A) // 2
                else:
                    k = len(q)
                best = []
                for _ in range(20):
                    B = r.sample(A, len(A))
                    best.append(ov(B[:k], B[k:]))
                print(n, m, len(q), "against", e, len(A), f"overlap {ov(q, A):.2f}, the most to hope for {st.mean(best):.2f}")


def pages2():
    sec = {l["page"]: l["section"] for l in grid.read_voynich()}
    for n in VOY:
        L = T.copy(n)
        for s, k in collections.Counter(sec[l["page"]] for l in L).most_common(4):
            Q = T.pages([l for l in L if sec[l["page"]] == s])
            print(n, "part", s, len(Q), "pages", " ".join(f"{c}: {st.mean(v):.2f} ({len(v)})" for c in ("q", "o", "d", "l", "y", "ch", "sh") for v in [partner(Q, c)] if len(v) > 4))
    for k, (kind, p) in importlib.import_module("meaning").texts().items():
        if kind == "method":
            q = [l for x in p for l in x]
            v = [(c, partner([q[i:i + 23] for i in range(0, len(q), 23)], c)) for c in ("q", "o", "d", "y", "ch")]
            print("not Voynich:", k, " ".join(f"{c}: {st.mean(x):.2f} ({len(x)})" for c, x in v if len(x) > 4))


def phrase2():
    M = importlib.import_module("meaning").texts()
    V = dict(VOY)
    for k, (kind, p) in M.items():
        if "Timm" in k or "Naibbe" in k:
            q = [l for x in p for l in x]
            V[k] = [q[i:i + 23] for i in range(0, len(q), 23)]
    for n, P in V.items():
        for k in (2, 3):
            def f(Q):
                c = collections.Counter(tuple(l[i:i + k]) for p in Q for l in p for i in range(len(l) - k + 1))
                return sum(v for v in c.values() if v > 1)
            x, m, hi = over(f, P, 200, key=lambda w: (w[0], w[-1]))
            print(n, k, "words:", x, "chance", round(m, 1), "highest", hi)


def above2():
    q = lambda P: [[l[1:-1] for l in p if len(l) > 3] for p in P]
    v = {n: above_one(q(P)) for n, P in VOY.items()}
    for k, (kind, p) in importlib.import_module("meaning").texts().items():
        if kind == "method" and ("Timm" in k or "Naibbe" in k):
            y = [l for x in p for l in x]
            v[k] = above_one(q([y[i:i + 23] for i in range(0, len(y), 23)]))
    R = {k: q(P) for k, P in T.rem(F).items()}
    for g in "PV":
        table(dict(P="German prose", V="German poems")[g] + ": straight above, 5 to 9, 10 to 14 letters off: times chance | count, chance, highest", v, pool(above_one, {k: P for k, P in R.items() if k[0] == g}), show=3)



def parts3():
    """Long words with ends and page held, and place in the line too: a word only swaps with one that has the same first and last letter and stands first, second, next to last, last or between."""
    r = random.Random(7)
    for n, P in VOY.items():
        def sh(p):
            g = collections.defaultdict(list)
            k = lambda l, i: (l[i][0], l[i][-1], "a" if i == 0 else "b" if i == 1 else "z" if i == len(l) - 1 else "y" if i == len(l) - 2 else "m")
            for l in p:
                for i in range(len(l)):
                    g[k(l, i)].append(l[i])
            for v in g.values():
                r.shuffle(v)
            return [[g[k(l, i)].pop() for i in range(len(l))] for l in p]
        f = lambda Q: W.cor([(len(a), len(b)) for a, b in adjacent(Q) if off(a, b) > 1])
        z = [f([sh(p) for p in P]) for _ in range(200)]
        print(n, f"{f(P):+.3f} chance {st.mean(z):+.3f} highest {max(z):+.3f}")


def left_one(P):
    """Long words: match, the same with first and last letters and page held, highest of 40, and what is left."""
    f = lambda Q: W.cor([(len(a), len(b)) for a, b in adjacent(Q) if off(a, b) > 1])
    x, m, hi = over(f, P, 40, key=lambda w: (w[0], w[-1]))
    return [x - m, x, m, hi]


def parts4():
    real = pool(left_one, real_texts())
    table("long words with first letter, last letter and page held: left over | match, chance, highest chance", {n: left_one(P) for n, P in VOY.items()}, real, show=8)
    print("   real texts above their own highest chance:", sum(x[1] > x[3] for x in real.values()), "of", len(real))


def parts5():
    """What the leftover is made of: letters counted in one word against the same letters in the next, first and last letters and page held. And the fakes."""
    for n, P in VOY.items():
        for nm, a, far in [("length, words 3+ letters apart", len, 2)] + [("how many " + c, (lambda c: lambda w: len(re.findall(c, w)))(c), 1) for c in ("e", "ee", "[ktpf]", "ch|sh", "i", "o", "d", "a")]:
            f = lambda Q: W.cor([(a(x), a(y)) for x, y in adjacent(Q) if off(x, y) > far])
            x, m, hi = over(f, P, 40, key=lambda w: (w[0], w[-1]))
            print(n, nm.ljust(32), f"{x:+.3f} chance {m:+.3f} highest {hi:+.3f}", "*" if x > hi else "")
    for k, (kind, p) in importlib.import_module("meaning").texts().items():
        if kind == "method":
            q = [l for x in p for l in x]
            print(k, "left over, match, chance, highest", " ".join(f"{v:+.3f}" for v in left_one([q[i:i + 23] for i in range(0, len(q), 23)])))


def front3():
    """Of all first words (four letters or more), how many are found nowhere else but are a known word with one letter in front? Third words the same way. And the German texts."""
    def one(P, skip):
        whole = collections.Counter(w for p in P for l in p for w in l[1:])
        a = [l[0] for p in P for i, l in enumerate(p) if len(l) > 3 and (i or not skip) and len(l[0]) > 3]
        b = [l[2] for p in P for i, l in enumerate(p) if len(l) > 3 and (i or not skip) and len(l[2]) > 3]
        return [sum(not whole[w] and whole[w[1:]] >= 2 for w in a) / len(a), sum(whole[w] == 1 and whole[w[1:]] >= 2 for w in b) / len(b), len(a)]
    for n, P in VOY.items():
        L = [l for l in T.copy(n) if not l["start"]]
        c = collections.Counter(w for l in T.copy(n) for w in l["w"][1:])
        h = [l["w"][0] for l in L if len(l["w"]) > 3 and len(l["w"][0]) > 3]
        h = collections.Counter(w[0] for w in h if not c[w] and c[w[1:]] >= 2)
        print(n, "first %.1f%%, third %.1f%%, %d lines" % tuple(x * (100 if k < 2 else 1) for k, x in enumerate(one(P, True))), h.most_common(7))
    R = {k: one(P, False) for k, P in T.rem(F).items()}
    q = sorted(((x[0], x[1], k) for k, x in R.items()), reverse=True)
    print("German", len(q), "middle first %.1f%%" % (100 * st.median(x[0] for x in q)), "third %.1f%%" % (100 * st.median(x[1] for x in q)), "highest", [(k[:34], round(100 * a, 1), round(100 * b, 1)) for a, b, k in q[:4]])


if __name__ == "__main__":
    globals()[sys.argv[2]]()
