"""Can a short list of letter changes turn one way of writing the Voynich (A) into the other (B)?

    python voynich/tools/a-into-b.py FOLDER     FOLDER as in texts_all.py

A program picks changes one at a time: a letter for another at the start, end or anywhere, a letter dropped or added at the start or end, one
ending for another, one beginning for another. Each pick is the one that brings the A words closest to the B words on half the pages. Then both
are compared on the other half. Distance is Jensen-Shannon between how often each word is used. The floor is two halves of B. "Closed" is how
much of the way from A to that floor the changes go. The same is done for quimqu's fakes, German manuscripts and Bible pairs, some close
relatives and some not. Writes meaning/a-into-b.tsv.
"""
import collections, concurrent.futures as cf, importlib, itertools, math, pathlib, random, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid, texts_all as T
M = importlib.import_module("middles")
SIGN = re.compile(r"c[tkpf]h|ch|sh|.")
STEPS = 20


def js(p, q):
    P, Q = sum(p.values()), sum(q.values())
    s = 0
    for w in set(p) | set(q):
        a, b = p.get(w, 0) / P, q.get(w, 0) / Q
        m = (a + b) / 2
        s += (a * math.log2(a / m) if a else 0) + (b * math.log2(b / m) if b else 0)
    return s / 2


def rules(ca, cb):
    n = collections.Counter()
    for c in (ca, cb):
        for w, k in c.items():
            n.update({s: k for s in set(w)})
    S = [s for s, _ in n.most_common(18)]
    tops = lambda f: [x for x, _ in sum((collections.Counter({k: v for k, v in f(c).most_common(12)}) for c in (ca, cb)), collections.Counter()).most_common(16)]

    def ends(c, back):
        o = collections.Counter()
        for w, k in c.items():
            for i in (1, 2, 3):
                if len(w) > i:
                    o[w[-i:] if back else w[:i]] += k
        return o
    E, F = tops(lambda c: ends(c, True)), tops(lambda c: ends(c, False))
    R = [("any", (a,), b) for a in S for b in [(x,) for x in S] + [()] if b != (a,)]
    R += [("end", a, b) for a in E for b in E + [()] if a != b] + [("start", a, b) for a in F for b in F + [()] if a != b]
    return R + [("add end", (), (s,)) for s in S] + [("add start", (), (s,)) for s in S]


def use(r, w):
    k, a, b = r
    if k == "any":
        return tuple(itertools.chain(*(b if s == a[0] else (s,) for s in w))) or w if a[0] in w else w
    if k == "end":
        return w[:-len(a)] + b if len(w) > len(a) and w[-len(a):] == a else w
    if k == "start":
        return b + w[len(a):] if len(w) > len(a) and w[:len(a)] == a else w
    return w + b if k == "add end" else b + w


def learn(job):
    name, kind, A, B = job
    r = random.Random(1)
    count = lambda P: collections.Counter(w for p in P for w in p)
    half = lambda P, h: [p for i, p in enumerate(P) if i % 2 == h]
    out = []
    for h in (0, 1):
        ca, cb, ta, tb = count(half(A, h)), count(half(B, h)), count(half(A, 1 - h)), count(half(B, 1 - h))
        N = sum(cb.values())
        first, floor = js(ta, tb), js(cb, tb)
        terms = lambda a, b: (a * math.log2(2 * a / (a + b)) if a else 0) + (b * math.log2(2 * b / (a + b)) if b else 0)
        R, took, cur = rules(ca, cb), [], {w: k / sum(ca.values()) for w, k in ca.items()}
        q = {w: k / N for w, k in cb.items()}
        for _ in range(STEPS):
            best = (0, None)
            for x in R:
                d = collections.defaultdict(float)
                for w, k in cur.items():
                    v = use(x, w)
                    if v != w:
                        d[w] -= k
                        d[v] += k
                if d:
                    g = sum(terms(cur.get(w, 0), q.get(w, 0)) - terms(max(0, cur.get(w, 0) + e), q.get(w, 0)) for w, e in d.items())
                    if g > best[0]:
                        best = (g, x)
            if not best[1] or best[0] < .0005:
                break
            took.append(best[1])
            new = collections.defaultdict(float)
            for w, k in cur.items():
                new[use(best[1], w)] += k
            cur = dict(new)

        def run(c, n):
            o = collections.Counter()
            for w, k in c.items():
                for x in took[:n]:
                    w = use(x, w)
                o[w] += k
            return o
        out.append((first, floor, [js(run(ta, n), tb) for n in range(len(took) + 1)], took))
    return name, kind, out


def chop(L, n, size=250):
    w = L[:n]
    return [w[i:i + size] for i in range(0, len(w), size)]


def main():
    jobs = []
    for n, g in [(n, M.voy(n)) for n in ("ZL", "IT")] + [(f"fake {k}", M.fake(k)) for k in M.FAKES[:3]]:
        P = {k: [tuple(SIGN.findall(w)) for l in p for w in l] for k, p in g.items()}
        leaf = lambda k: int((re.match(r"f(\d+)", k) or [0, 999])[1])
        A, B = [p for k, p in P.items() if T.CUR[k] == "A"], [p for k, p in P.items() if T.CUR[k] == "B"]
        jobs.append((f"{n}: A into B", "voynich", A, B))
        jobs.append((f"{n}: A into B, plant pages", "voynich", [p for k, p in P.items() if T.CUR[k] == "A" and leaf(k) < 67], [p for k, p in P.items() if T.CUR[k] == "B" and leaf(k) < 67]))
        star, bath = [p for k, p in P.items() if 102 < leaf(k) < 999 and T.CUR[k] == "B"], [p for k, p in P.items() if 74 < leaf(k) < 85]
        jobs.append((f"{n}: B bathing into B stars", "voynich", bath, star))
    b = {k[7:]: [tuple(w) for p in P for l in p for w in l] for k, P in T.bible(M.B.F).items()}
    for x, y, kind in (("Spanish", "Portuguese", "close"), ("Italian", "Spanish", "close"), ("Danish", "Norwegian", "close"), ("Czech", "Slovak", "close"), ("Swedish", "Danish", "close"), ("French", "Italian", "related"), ("Latin", "Italian", "related"), ("English", "German", "related"),
                       ("English", "Finnish", "unrelated"), ("Latin", "Finnish", "unrelated"), ("Turkish", "German", "unrelated"), ("Hungarian", "Spanish", "unrelated"), ("Vietnamese", "Latin", "unrelated")):
        if x in b and y in b:
            jobs.append((f"{x} into {y}", kind, chop(b[x], 8000), chop(b[y][10000:], 14000)))
        else:
            print("not here:", x if x not in b else y)
    rem = list(T.rem(M.B.F).items())
    r = random.Random(3)
    ok = [(k, [tuple(w) for p in P for l in p for w in l]) for k, P in rem]
    ok = [(k, w) for k, w in ok if len(w) > 14000]
    for _ in range(8):
        (k1, u), (k2, v) = r.sample(ok, 2)
        jobs.append((f"German: {k1[2:22]} into {k2[2:22]}", "same language", chop(u, 8000), chop(v, 14000)))
    with cf.ProcessPoolExecutor(14) as ex:
        R = list(ex.map(learn, jobs))
    rows = []
    for name, kind, o in R:
        a, f = st.mean(x[0] for x in o), st.mean(x[1] for x in o)
        end = st.mean(x[2][-1] for x in o)
        five = st.mean(x[2][min(5, len(x[2]) - 1)] for x in o)
        rows.append([kind, name, a, five, end, f, (a - five) / (a - f), (a - end) / (a - f)])
        show = lambda t: " ".join(f"{k}:{''.join(x)}>{''.join(y) or '-'}" for k, x, y in t[:7])
        print(kind.ljust(14), name.ljust(52), f"apart {a:.3f} after 5 {five:.3f} after {STEPS} {end:.3f} floor {f:.3f} | closed {rows[-1][6]:.0%}, {rows[-1][7]:.0%} |", show(o[0][3]) if kind == "voynich" else "")
    M_ = grid.ROOT / "meaning/a-into-b.tsv"
    M_.write_text("# written by tools/a-into-b.py\nkind\tpair\tapart\tafter_5\tafter_20\tfloor\tclosed_5\tclosed_20\n" + "\n".join("\t".join(f"{v:.4f}" if isinstance(v, float) else v for v in r) for r in rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
