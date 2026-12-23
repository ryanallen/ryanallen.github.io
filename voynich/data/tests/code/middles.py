"""What sits in the middle of Voynich words once the spelling at the ends is set aside. The Voynich in two typed copies, each way of
writing (A and B) apart, beside quimqu's five fakes cut into the same pages. Development pages only.

    python voynich/tools/middles.py FOLDER TEST     FOLDER as in texts_all.py; TEST: reach under fade near topic

reach   how far does the match between middles go: one to six words along, over the line break, and straight below. Each score is less
        what words with the same first and last letter give when they change places inside the page. Writes meaning/middles-reach.tsv
under   with one fixed change (no q, no first o, sh as ch, one tall letter), do the cores keep to pages, share lines and follow each
        other? Beside the plain words and beside the wrong words joined 20 times. Writes meaning/middles-under.tsv
fade    letters shared by two middles, by how many lines apart the words are, beside German handwritten books with their own lines.
        Writes meaning/middles-fade.tsv
near    the same with place in the line held too and the first and last words of lines left out. Writes meaning/middles-near.tsv
topic   does a new paragraph change the words, page and distance held, beside medieval cookbooks (each file is
        https://gams.uni-graz.at/o:corema.NAME/TEI_SOURCE, saved as sources/corpora/corema/NAME.xml). Writes meaning/middles-topic.tsv
"""
import collections, concurrent.futures as cf, html, importlib, pathlib, random, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid, texts_all as T
B = importlib.import_module("best-fake")
I, W = B.I, B.I.W
FAKES = B.NAMES[1:]
KEY = lambda w: (w[0], w[-1])
PARTS = [("length", len)] + [(n, (lambda c: lambda w: len(re.findall(c, w[1:-1])))(c)) for n, c in (("e", "e"), ("tall letters", "[ktpf]"), ("o", "o"), ("d", "d"), ("ch and sh", "ch|sh"))]


def fake(name):
    g = collections.OrderedDict()
    for t in (B.OUT / f"{name}.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"<([^.>]+)\.([^,>]+),[^>]*>\s*(.*)", t)
        if m and m.group(1) in T.DEV:
            w = [x for x in re.sub(r"<[^>]*>", ".", m.group(3)).replace("{", "").replace("}", "").strip().split(".") if x]
            if w:
                g.setdefault(m.group(1), []).append(w)
    return g


def voy(name):
    g = collections.OrderedDict()
    for l in T.copy(name):
        g.setdefault(l["page"], []).append(l["w"])
    return g


def texts():
    out = {}
    for n in ("ZL", "IT", *FAKES):
        g = voy(n) if n in ("ZL", "IT") else fake(n)
        for who in ("all", "A", "B"):
            out[n, who] = [p for k, p in g.items() if who == "all" or T.CUR[k] == who]
    return out


def places():
    out = {f"{d} along": (lambda P, d=d: [(l[i], l[i + d]) for p in P for l in p for i in range(len(l) - d)]) for d in range(1, 7)}

    def over(P, d):
        r = []
        for p in P:
            for a, b in zip(p, p[1:]):
                r += [(a[-1 - i], b[d - 1 - i]) for i in range(d) if i < len(a) and d - 1 - i < len(b)]
        return r
    out.update({f"{d} along, over the line break": (lambda P, d=d: over(P, d)) for d in range(1, 7)})
    out["straight below"] = lambda P: [(a[i], b[i]) for p in P for a, b in zip(p, p[1:]) for i in range(min(len(a), len(b)))]
    return out


def reach_one(job):
    (n, who), P = job
    r = random.Random(3)
    SH = [[I.shuffle_page(p, r, KEY) for p in P] for _ in range(60)]
    out = {}
    for name, f in places().items():
        def score(Q):
            v = [(a, b) for a, b in f(Q) if len(a) > 2 and len(b) > 2 and I.off(a, b) > 1]
            return [W.cor([(g(a), g(b)) for a, b in v]) for _, g in PARTS]
        x, z = score(P), [score(Q) for Q in SH]
        m = [st.mean(c) for c in zip(*z)]
        left = [a - b for a, b in zip(x, m)]
        luck = [st.mean(a - b for a, b in zip(q, m)) for q in z]
        out[name] = (st.mean(left), st.pstdev(luck), left)
    return (n, who), out


def reach():
    X = texts()
    with cf.ProcessPoolExecutor(14) as ex:
        R = dict(ex.map(reach_one, X.items()))
    rows = []
    for who in ("all", "A", "B"):
        print(f"\n{who}: match between middles less chance, mean of {len(PARTS)} counts (spread of luck); fakes: mean, lowest to highest")
        for name in places():
            f = [R[k, who][name][0] for k in FAKES]
            z, i = R["ZL", who][name], R["IT", who][name]
            print("  ", name.ljust(30), f"ZL {z[0]:+.3f} ({z[1]:.3f})  IT {i[0]:+.3f} ({i[1]:.3f})  fakes {st.mean(f):+.3f} ({min(f):+.3f} to {max(f):+.3f})", " ".join(f"{n} {v:+.3f}" for (n, _), v in zip(PARTS, z[2])))
            rows.append([who, name, z[0], z[1], i[0], i[1], st.mean(f), min(f), max(f)] + z[2])
    write("reach", ["writer", "place", "ZL", "ZL_luck", "IT", "IT_luck", "fakes", "fake_lowest", "fake_highest"] + ["ZL " + n for n, _ in PARTS], rows)


def write(test, head, rows):
    (grid.ROOT / f"meaning/middles-{test}.tsv").write_text(f"# written by tools/middles.py {test}\n" + "\t".join(head) + "\n" + "\n".join("\t".join(f"{v:.4f}" if isinstance(v, float) else str(v) for v in r) for r in rows) + "\n", encoding="utf-8")


def change(w):
    x = re.sub(r"^q(?=.)", "", w)
    x = re.sub(r"^o(?=..)", "", x)
    return re.sub("[tpf]", "k", x.replace("sh", "ch")) or w


def wrong(P, r):
    """Every word takes the core of another word about as common, so as many words are joined, but the wrong ones."""
    c = collections.Counter(w for p in P for l in p for w in l)
    band = collections.defaultdict(list)
    for w in c:
        band[min(8, c[w].bit_length())].append(w)
    m = {}
    for v in band.values():
        x = [change(w) for w in v]
        r.shuffle(x)
        m.update(zip(v, x))
    return m


def spread(P, m, r):
    """Pages a word is on over the pages it would be on if words fell anywhere, words used 5 times or more. Lower keeps to pages more."""
    Q = [[m(w) for l in p for w in l] for p in P]
    c = collections.Counter(w for p in Q for w in p)
    on = collections.Counter(w for p in Q for w in set(p))
    flat = [w for p in Q for w in p]
    e = collections.Counter()
    for _ in range(10):
        r.shuffle(flat)
        i = 0
        for p in Q:
            e.update(set(flat[i:i + len(p)]))
            i += len(p)
    v = [(on[w], e[w] / 10) for w in c if c[w] >= 5]
    return sum(a for a, _ in v) / sum(b for _, b in v)


def follow(P, m, r, n=20):
    """Pairs of cores that come back on two or more pages, over what words with the same first and last letter give."""
    def f(Q):
        c = collections.defaultdict(set)
        k = collections.Counter()
        for i, p in enumerate(Q):
            for l in p:
                x = [m(w) for w in l]
                for a, b in zip(x, x[1:]):
                    c[a, b].add(i)
                    k[a, b] += 1
        return sum(k[t] for t in c if len(c[t]) > 1)
    return f(P) / st.mean(f([I.shuffle_page(p, r, KEY) for p in P]) for _ in range(n))


def under_one(job):
    (n, who), P, how = job
    r = random.Random(100 + how)
    m = (lambda w: w) if how == -1 else change if how == 0 else wrong(P, r).__getitem__
    Q = [[[m(w) for w in l] for l in p] for p in P]
    k = 6 if how < 1 else 2
    return (n, who), how, (spread(P, m, r), st.mean(B.replication(Q, seed=s)[0] for s in range(21, 21 + k)), follow(P, m, r))


def under():
    X = texts()
    jobs = [(k, P, how) for k, P in X.items() for how in range(-1, 21)]
    with cf.ProcessPoolExecutor(14) as ex:
        R = {(k, how): v for k, how, v in ex.map(under_one, jobs, chunksize=2)}
    rows = []
    for j, t in enumerate(("keep to pages (lower is more)", "share lines in both halves", "follow each other")):
        print("\n" + t)
        for who in ("all", "A", "B"):
            for n in ("ZL", "IT", *FAKES):
                v = [R[(n, who), h][j] for h in range(1, 21)]
                a, b = R[(n, who), -1][j], R[(n, who), 0][j]
                print("  ", who.ljust(4), n.ljust(13), f"plain {a:+.3f} | cores {b:+.3f} | wrong words joined {st.mean(v):+.3f} ({min(v):+.3f} to {max(v):+.3f})")
                rows.append([t, who, n, a, b, st.mean(v), min(v), max(v)])
    write("under", ["test", "writer", "text", "plain", "cores", "wrong_mean", "wrong_lowest", "wrong_highest"], rows)


GAPS = ["next word", "same line, 2 to 3 on", "same line, 4 or more on", "straight below", "line below, 1 or 2 across", "line below, 3 or more across", "2 lines down", "3 lines down", "4 to 6 lines down", "7 to 10 lines down"]


def fade_one(job):
    name, P = job
    r = random.Random(4)
    bag = {w: collections.Counter(w[1:-1]) for p in P for l in p for w in l}
    memo = {}

    def pair(a, b):
        k = (a, b) if a < b else (b, a)
        if k not in memo:
            memo[k] = None if len(a) < 3 or len(b) < 3 or I.off(a, b) < 2 else (sum((bag[a] & bag[b]).values()), (len(a) + len(b) - 4) / 2)
        return memo[k]

    def score(Q):
        s = {g: [0, 0] for g in GAPS}

        def add(g, a, b):
            v = pair(a, b)
            if v:
                s[g][0] += v[0]
                s[g][1] += v[1]
        for p in Q:
            for i, l in enumerate(p):
                for x, a in enumerate(l):
                    for y in range(x + 1, len(l)):
                        add(GAPS[0] if y == x + 1 else GAPS[1] if y < x + 4 else GAPS[2], a, l[y])
                    for d in range(1, 11):
                        if i + d < len(p):
                            for y, b in enumerate(p[i + d]):
                                add((GAPS[3] if x == y else GAPS[4] if abs(x - y) < 3 else GAPS[5]) if d == 1 else GAPS[6] if d == 2 else GAPS[7] if d == 3 else GAPS[8] if d < 7 else GAPS[9], a, b)
        return [a / b if b else 0 for a, b in s.values()]
    x = score(P)
    z = [score([I.shuffle_page(p, r, KEY) for p in P]) for _ in range(8)]
    return name, [100 * (a / st.mean(c) - 1) if st.mean(c) else 0 for a, c in zip(x, zip(*z))], [100 * st.pstdev(c) / st.mean(c) if st.mean(c) else 0 for c in zip(*z)]


def fade():
    jobs = [(f"{n}, {who}", P) for (n, who), P in texts().items()]
    jobs += [(k, P[:190]) for k, P in T.rem(B.F).items()]
    with cf.ProcessPoolExecutor(14) as ex:
        R = {n: (x, s) for n, x, s in ex.map(fade_one, jobs)}
    german = {k: v for k, v in R.items() if k[:2] in ("P ", "V ")}
    print("letters shared by middles, percent over chance |", len(german), "German books")
    rows = []
    for i, g in enumerate(GAPS):
        q = sorted(v[0][i] for v in german.values())
        pr, ve = (st.median(v[0][i] for k, v in german.items() if k[0] == c) for c in "PV")
        f = [R[f"{n}, all"][0][i] for n in FAKES]
        v = [R[f"{n}, {w}"][0][i] for w in ("all", "A", "B") for n in ("ZL", "IT")]
        print("  ", g.ljust(30), "ZL %+.1f IT %+.1f | A %+.1f %+.1f | B %+.1f %+.1f" % tuple(v), f"(luck {R['ZL, all'][1][i]:.1f}) | fakes {st.mean(f):+.1f} ({min(f):+.1f} to {max(f):+.1f}) | German prose {pr:+.1f}, verse {ve:+.1f}, {q[0]:+.1f} to {q[-1]:+.1f}, above ZL {sum(x > v[0] for x in q)}")
        rows.append([g] + v + [st.mean(f), min(f), max(f), pr, ve, q[0], q[-1]])
    write("fade", ["place", "ZL", "IT", "ZL_A", "IT_A", "ZL_B", "IT_B", "fakes", "fake_lowest", "fake_highest", "german_prose", "german_verse", "german_lowest", "german_highest"], rows)


DOWN = ["below, straight or 1 across", "below, 2 to 3 across", "below, 4 or more across", "2 down, straight or 1 across", "3 to 5 down, straight or 1 across", "next word", "same line, 4 or more on"]


def place(l, i):
    """A word may only swap with one that has the same first and last letter and stands in the same fifth of its line."""
    return l[i][0], l[i][-1], min(4, 5 * i // len(l))


def near_one(job):
    name, P = job
    r = random.Random(6)
    P = [[l for l in p if len(l) > 5] for p in P]

    def sh(p):
        g = collections.defaultdict(list)
        for l in p:
            for i in range(len(l)):
                g[place(l, i)].append(l[i])
        for v in g.values():
            r.shuffle(v)
        return [[g[place(l, i)].pop() for i in range(len(l))] for l in p]
    bag = {w: collections.Counter(w[1:-1]) for p in P for l in p for w in l}

    def score(Q):
        s = [[0, 0] for _ in DOWN]

        def add(g, a, b):
            if len(a) > 2 and len(b) > 2 and I.off(a, b) > 1:
                s[g][0] += sum((bag[a] & bag[b]).values())
                s[g][1] += (len(a) + len(b) - 4) / 2
        for p in Q:
            for i, l in enumerate(p):
                for x in range(1, len(l) - 1):
                    for y in range(x + 1, len(l) - 1):
                        if y == x + 1 or y > x + 3:
                            add(5 if y == x + 1 else 6, l[x], l[y])
                    for d in range(1, 6):
                        if i + d < len(p):
                            m = p[i + d]
                            for y in range(1, len(m) - 1):
                                c = abs(x - y)
                                if d == 1:
                                    add(0 if c < 2 else 1 if c < 4 else 2, l[x], m[y])
                                elif c < 2:
                                    add(3 if d == 2 else 4, l[x], m[y])
        return [a / b if b else 0 for a, b in s]
    x = score(P)
    z = [score([sh(p) for p in P]) for _ in range(20)]
    return name, [100 * (a / st.mean(c) - 1) if st.mean(c) else 0 for a, c in zip(x, zip(*z))], [100 * st.pstdev(c) / st.mean(c) if st.mean(c) else 0 for c in zip(*z)]


def near():
    jobs = [(f"{n}, {who}", P) for (n, who), P in texts().items()]
    jobs += [(k, P[:190]) for k, P in T.rem(B.F).items()]
    for k, (kind, p) in importlib.import_module("meaning").texts().items():
        if kind == "method":
            jobs.append(("made: " + k, [q[i:i + 23] for q in [[l for x in p for l in x]] for i in range(0, len(q), 23)]))
    with cf.ProcessPoolExecutor(14) as ex:
        R = {n: (x, s) for n, x, s in ex.map(near_one, jobs)}
    rows = []
    print("letters shared by middles, percent over chance, place in the line held, first and last words of lines left out")
    for i, g in enumerate(DOWN):
        q = {c: sorted(v[0][i] for k, v in R.items() if k[:2] == c + " ") for c in "PV"}
        f = [R[f"{n}, all"][0][i] for n in FAKES]
        v = [R[f"{n}, {w}"][0][i] for w in ("all", "A", "B") for n in ("ZL", "IT")]
        print("  ", g.ljust(34), "ZL %+.1f IT %+.1f | A %+.1f %+.1f | B %+.1f %+.1f" % tuple(v), f"(luck {R['ZL, all'][1][i]:.1f}) | fakes {st.mean(f):+.1f} ({min(f):+.1f} to {max(f):+.1f}) |", " | ".join(f"{n} {st.median(q[c]):+.1f}, highest {q[c][-1]:+.1f}, above ZL {sum(x > v[0] for x in q[c])} of {len(q[c])}" for c, n in (("P", "prose"), ("V", "verse"))))
        rows.append([g] + v + [st.mean(f), min(f), max(f), st.median(q["P"]), q["P"][-1], st.median(q["V"]), q["V"][-1]])
    for k, (x, s) in R.items():
        if k.startswith("made"):
            print("  ", k[:46].ljust(48), " ".join(f"{a:+.1f}({b:.1f})" for a, b in zip(x, s)))
    write("near", ["place", "ZL", "IT", "ZL_A", "IT_A", "ZL_B", "IT_B", "fakes", "fake_lowest", "fake_highest", "prose", "prose_highest", "verse", "verse_highest"], rows)


def reset_pages(n):
    """Pages of (words, paragraph number, opens a paragraph)."""
    g, k = collections.OrderedDict(), 0
    for l in T.copy(n):
        k += bool(l["start"])
        g.setdefault(l["page"], []).append((l["w"], k, bool(l["start"])))
    return g


def cookbooks():
    """CoReMA's medieval cookbooks (gams.uni-graz.at, CC BY 4.0, sources/corpora/corema) with their own pages and lines. A recipe is a
    <seg>; a line where a recipe or its title starts counts as opening it. Short forms are written out."""
    out = {}
    for f in sorted((grid.ROOT / "sources/corpora/corema").glob("*.xml")):
        x = f.read_text(encoding="utf-8", errors="replace")
        x = x[x.find("<ab>"):]
        x = re.sub(r"(?s)<(note|am|del|fw|figDesc|desc)\b[^>]*?(?<!/)>.*?</\1>", "", x)
        pages, k, first = [], 0, False
        ws, line_open = [], False

        def end():
            nonlocal ws, line_open
            if pages and len(ws) > 3 and k:
                pages[-1].append((ws, k, line_open))
            ws, line_open = [], False
        depth, buf, heading = 0, "", []
        for m in re.finditer(r"<(/?)(\w+)([^>]*)>|([^<]+)", re.sub(r"\s+", " ", x)):
            shut, tag, att, txt = m.groups()
            if txt:
                buf += html.unescape(txt)
                if any(heading) and txt.strip():
                    line_open = True
                continue
            if tag in ("lb", "pb", "cb") and not shut:
                ws += [w for w in (T.norm(v) for v in buf.split()) if w]
                buf = ""
                end()
                if tag == "pb":
                    pages.append([])
            elif tag == "seg" and not att.endswith("/"):
                depth += -1 if shut else 1
                if not shut and depth == 1:
                    k += 1
                    line_open = True
            elif tag == "hi" and not att.endswith("/"):
                if shut:
                    heading and heading.pop()
                else:
                    heading.append("heading" in att)
        ws += [w for w in (T.norm(v) for v in buf.split()) if w]
        end()
        pages = [p for p in pages if len(p) > 4]
        if sum(map(len, pages)) > 350:
            out[f"cookbook {f.stem}"] = pages
    return out


def sectioned():
    """Pages of (words, paragraph, opens it). The Voynich and its fakes with their own lines; three old books of recipes and herbs cut
    every 9 words inside each recipe, 23 lines to a page, titles left out."""
    out = {}
    for n in ("ZL", "IT"):
        for who in ("A", "B"):
            out[f"Voynich {n}, {who}"] = [p for k, p in reset_pages(n).items() if T.CUR[k] == who]
        leaf = lambda k: int((re.match(r"f(\d+)", k) or [0, 0])[1])
        out[f"Voynich {n}, starred pages"] = [p for k, p in reset_pages(n).items() if leaf(k) > 102]
        out[f"Voynich {n}, bathing pages"] = [p for k, p in reset_pages(n).items() if 74 < leaf(k) < 85]
    for n in FAKES:
        P, S = B.read(n)
        k, Q = 0, []
        for p, s in zip(P, S):
            q = []
            for l, o in zip(p, s):
                k += o
                q.append((l, k, o))
            Q.append(q)
        cur = [T.CUR[k] for k in fake(n)]
        out[f"fake {n[-1]}, B"] = [q for q, c in zip(Q, cur) if c == "B"]
    words = lambda t: [w for w in (T.norm(x) for x in re.split(r"[^\w]+", t)) if w]
    herb = [l["body"].split(".") for l in grid.read_alchemical((grid.CONTROLS / "alchemical-herbal-ponzi.src").read_text(encoding="utf-8", errors="replace")) if l["unit"] == "P"]
    ric = collections.OrderedDict()
    for l in grid.read_ricette((grid.CONTROLS / "ricette-raw.txt").read_text(encoding="utf-8", errors="replace")):
        ric.setdefault(l["locus"], []).extend(x for x in l["body"].split(".") if x)
    spise, now = [], None
    for l in (grid.ROOT / "sources/corpora/german-guter-spise/text.txt").read_text(encoding="utf-8").splitlines():
        if re.match(r"\(?\d+\s?[a-z]?\)?\.?\s+\S", l) and len(l) < 90:
            now = []
            spise.append(now)
        elif now is not None:
            now += words(re.sub(r"\[\d+\]", " ", l))
    for n, R in (("Latin herbs (Alchemical Herbal)", herb), ("Italian recipes (LVII Ricette)", list(ric.values())), ("German recipes (Guoter Spise)", spise)):
        L = [(w[i:i + 9], k, i == 0) for k, w in enumerate(R) for i in range(0, len(w), 9) if len(w[i:i + 9]) > 4]
        out[n] = [L[i:i + 23] for i in range(0, len(L), 23)]
    out.update(cookbooks())
    return out


def matched(rows):
    """How many times likelier a word is to come back over into the next paragraph than inside its own, with page and distance held (Mantel and
    Haenszel). Under 1: a new paragraph changes the words."""
    up = down = 0
    for p in rows:
        for a, n, b, m in p:
            if n and m:
                up += b * n / (n + m)
                down += a * m / (n + m)
    return up / down if down else float("nan")


def topic_one(job):
    """Pairs of lines 2 to far apart on one page, lines that open a paragraph left out. Only pages and distances with both kinds count."""
    name, g, far, letters = job
    r = random.Random(9)
    rows, seen = [], 0
    for ls in g:
        page = []
        c = [collections.Counter(w for w in l if len(w) >= letters) for l, _, _ in ls]
        n = [sum(x.values()) for x in c]
        for d in range(2, far + 1):
            s = [0, 0, 0, 0]
            for i in range(len(ls) - d):
                if not ls[i][2] and not ls[i + d][2]:
                    h = 2 * (ls[i][1] != ls[i + d][1])
                    s[h] += sum(c[i][w] * c[i + d][w] for w in c[i])
                    s[h + 1] += n[i] * n[i + d]
            page.append(s)
            seen += s[2] if s[1] else 0
        rows.append(page)
    v = sorted(x for x in (matched([r.choice(rows) for _ in rows]) for _ in range(1000)) if x == x)
    return name, letters, far, len(g), sum(l[2] for p in g for l in p), seen, matched(rows), v[int(.025 * len(v))] if v else 0, v[int(.975 * len(v))] if v else 0


def topic():
    X = sectioned()
    jobs = [(n, g, far, k) for far in (4, 6) for k in (1, 4) for n, g in X.items()]
    with cf.ProcessPoolExecutor(14) as ex:
        R = list(ex.map(topic_one, jobs, chunksize=4))
    print("a word comes back in the next paragraph, times as likely as in its own, same page and same distance")
    for far in (4, 6):
        for k in (1, 4):
            q = sorted((r for r in R if r[1:3] == (k, far) and r[0].startswith("cookbook") and r[5] >= 30), key=lambda r: r[6])
            print(f"lines 2 to {far} apart, words of {k} letters or more: {len(q)} cookbooks, middle {st.median(r[6] for r in q):.2f}, {q[0][6]:.2f} to {q[-1][6]:.2f}, under 1: {sum(r[6] < 1 for r in q)}, whole range under 1: {sum(r[8] < 1 for r in q)}")
            for r in R:
                if r[1:3] == (k, far) and not r[0].startswith("cookbook"):
                    print("   ", r[0].ljust(34), f"{r[6]:.2f} ({r[7]:.2f} to {r[8]:.2f}) seen {r[5]} | cookbooks lower: {sum(x[6] < r[6] for x in q)}")
    write("topic", ["text", "letters", "lines_apart_up_to", "pages", "paragraphs", "seen_in_next", "next_over_same", "low95", "high95"], R)


if __name__ == "__main__":
    globals()[sys.argv[2]]()
