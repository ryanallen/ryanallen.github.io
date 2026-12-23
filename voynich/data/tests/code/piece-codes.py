"""Could the Voynich be a real text, cut into pieces, with several Voynich words standing for each piece?

    python voynich/tools/piece-codes.py FOLDER DIR PYTHON [CUTS CHOICES OUT.tsv]     arguments as in drift-tune.py; lists with commas

The code gets every help. It uses the Voynich's own words, each about as often as the book does, on the book's own lines, with one code book for
the pages written the first way and one for the second. So the look of the words and how common they are come free, and only their order is
tested. A piece gets as many words as it takes to cover it.

  cut      letter, pair (two letters, spaces dropped), syllable, or word; k6 sorts the letters into 6 groups and writes only the group, and k1
           has one group, so it says nothing and shows what this way of writing scores by itself
  alike    the words that stand for one piece look alike, or are dealt out by count alone
  choice   which of a piece's words is written: any; fits (follows the Voynich's rules for the word before and the ends of lines); habits (fits,
           and the letter habits of tools/drift-write.py with the settings in meaning/drift-winner.json). habits:0.4:2 has the habits at 0.4 of their strength,
           and makes a word 2 times likelier again for each of the 15 words before that it is a letter away from
  text     Latin, Italian, German, or the same pieces in a jumbled order, which say nothing

    python voynich/tools/piece-codes.py race FOLDER DIR PYTHON ROUNDS OUT.tsv [TEXTS]

tunes each kind of code in rounds, every kind with the same number of tries, then scores its three best settings on new books, on the odd and the
even leaves. TEXTS (names in meaning.py, with commas) writes those last books from other texts than the Bibles. The settings: power (strength of the habits), rule (how closely the rules for neighbors and line ends are kept), echo (a word like
one of the 15 before), again (the same word as one of those), recall (a word that followed the last word before), page (a word already on the page).

Scored on the 27 rules of drift-tune.py over the odd leaves, and on whether pairs of words keep turning up together (best-fake.py). Writes
meaning/piece-codes.tsv.
"""
import collections, itertools, json, math, os, pathlib, random, re, runpy, statistics as st, subprocess, sys, tempfile
HERE = pathlib.Path(__file__).resolve().parent
SOURCES = {"Latin": "Latin", "Italian": "Italian", "German": "German"}
CUTS, CHOICES, SEEDS = ("letter", "pair", "syllable", "word"), ("any", "fits", "habits"), 2
OUT = "meaning/piece-codes.tsv"
SET = dict(power=(.02, 1.5, .6), echo=(.02, 20, .7), rule=(.3, 2, 1), again=(.02, 40, .3), recall=(.02, 200, 1), page=(.01, 20, .1))
KINDS = (("no message", "k1", 1), ("letters", "letter", 0), ("letters, jumbled", "letter", 1), ("letter pairs", "pair", 0), ("syllables", "syllable", 0))
if len(sys.argv) > 6 and sys.argv[1] not in ("write", "race"):
    CUTS, CHOICES, OUT = tuple(sys.argv[4].split(",")), tuple(sys.argv[5].split(",")), sys.argv[6]
V = "aeiouyàèéìíòóùúäöüâêîôûæœāēīōū"
SYL = re.compile(rf"[^{V}]*[{V}]+(?:[^{V}]+$|[^{V}](?=[^{V}]))?|[^{V}]+")


def pieces(words, cut):
    if cut == "word":
        return words
    if cut == "syllable":
        return [s for w in words for s in SYL.findall(w)]
    s = "".join(words)
    if cut[0] == "k":
        return [str(ord(c) % int(cut[1:])) for c in s]
    return list(s) if cut == "letter" else [s[i:i + 2] for i in range(0, len(s) - 1, 2)]


def book(need, have, alike, r):
    """{piece: [words]}: the common words first, each to the piece with the most left to cover, or to one whose words it looks like."""
    left, out = dict(need), {p: [] for p in need}
    grams = lambda w: {w[i:i + 2] for i in range(-1, len(w))} if len(w) > 1 else {w}
    kin = {p: collections.Counter() for p in need}
    for w, c in sorted(have.items(), key=lambda t: (-t[1], r.random())):
        empty = [p for p in left if not out[p]]
        best = max(left, key=left.get)
        if alike and out[best]:
            near = [p for p in left if left[p] >= max(c, .3 * left[best])] or [best]
            g = grams(w)
            best = max(near[:400], key=lambda p: sum(kin[p][x] for x in g) / (1 + sum(kin[p].values()) ** .5))
        elif len(empty) and left[best] < 1:
            best = empty[0]
        out[best].append(w)
        kin[best].update(grams(w))
        left[best] -= c
    spare = max(have, key=have.get)
    return {p: ws or [spare] for p, ws in out.items()}


def write(out, plan):
    import numpy as np
    plan = json.loads(pathlib.Path(plan).read_text(encoding="utf-8"))
    out = pathlib.Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    win = json.loads((HERE.parent / "meaning/drift-winner.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as d:
        (pathlib.Path(d) / "j").write_text("[]", encoding="utf-8")
        sys.argv = ["x", d + "/o", d + "/j"]
        g = runpy.run_path(str(HERE / "drift-write.py"))
        os.chdir(HERE)
    k, gl, L = g["sk"], g["sk"]["gl"], g["sk"]["L_ALL"]
    side = lambda l: "A" if l["lang"] == "A" else "B"
    have = {s: collections.Counter(w for l in L if side(l) == s for w in l["ws"]) for s in "AB"}
    lift = lambda c, b: {x: (c[x] + .5) / (sum(c.values()) + .5 * len(b)) / (b[x] / sum(b.values())) for x in b}
    start, end = {}, {}
    for s in "AB":
        t, e = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
        for l in L:
            if side(l) == s:
                for i, w in enumerate(l["ws"]):
                    t[k["start_tag"](l, i, l["ws"][i - 1] if i else None)][gl(w)[0]] += 1
                    e[i == len(l["ws"]) - 1][gl(w)[-1]] += 1
        base, tail = sum(t.values(), collections.Counter()), sum(e.values(), collections.Counter())
        start[s], end[s] = {a: lift(c, base) for a, c in t.items()}, {a: lift(c, tail) for a, c in e.items()}
    holes = lambda w: {w} | {w[:i] + w[i + 1:] for i in range(len(w))}
    by, near = collections.defaultdict(set), {}
    for w in set(have["A"]) | set(have["B"]):
        for h in holes(w):
            by[h].add(w)

    def kin(w):
        if w not in near:
            near[w] = {x for h in holes(w) for x in by[h]} - {w}
        return near[w]

    def pull(me):
        """What drift-write.py's like() multiplies a word's marks by, worked out once for all the words a piece could be."""
        far = me.used[:-3] if me.o["tired"] else []
        parts = me.m + [me.patches[me.row][me.at] if me.size[2] else None, me.long[me.row] if me.size[3] else None]
        v = sum((q * np.array(m, float) for q, m in zip(me.size, parts) if q), np.zeros(1))
        return v - me.o["tired"] * np.array(far, float).mean(0) if far else v

    for job in plan["jobs"]:
        kind, power, echo = (job["choice"].split(":") + ["1", "0"])[:3] if ":" in job.get("choice", "") else (job.get("choice"), 1, 0)
        power, echo, rule, again, recall, onpage = float(power), float(echo), 1, 0, 0, 0
        if "set" in job:
            kind, (power, echo, rule, again, recall, onpage) = "habits", (job["set"][x] for x in SET)
        r = random.Random(job["seed"])
        stream = plan["texts"][job["text"]][job["cut"]]
        n = sum(len(l["ws"]) for l in L)
        at = r.randrange(max(1, len(stream) - n))
        stream = (stream[at:] + stream[:at])[:n]
        if len(stream) < n:
            stream = list(itertools.islice(itertools.cycle(stream), n))
        if job["jumbled"]:
            r.shuffle(stream)
        it, need = iter(stream), {s: collections.Counter() for s in "AB"}
        P = [[next(it) for _ in l["ws"]] for l in L]
        for l, p in zip(L, P):
            need[side(l)].update(p)
        code = {s: book(need[s], have[s], job["alike"], r) for s in "AB" if need[s]}
        o = {**{a: b for a, b in win.items() if a != "famrep_adj"}, "adj_boost": win["famrep_adj"]}
        o.update({x: o[x] * power for x in ("patch", "wide", "tired")})
        sheets = {}

        def sheet(c, s, x):
            if (s, x) not in sheets:
                ends = []
                for at in (0, -1):
                    q = [gl(w)[at] for w in c]
                    names = sorted(set(q))
                    ends.append((names, np.array([names.index(v) for v in q])))
                sheets[s, x] = (c, np.array([have[s][w] for w in c], float), *ends, np.array([me.marks(w) for w in c], float), {w: i for i, w in enumerate(c)})
            return sheets[s, x]

        me, page, past = g["Person"](job["seed"], o), None, collections.deque(maxlen=15)
        after, here = collections.defaultdict(collections.Counter), collections.Counter()
        with open(out / f"{job['name']}.txt", "w", encoding="utf-8", newline="\n") as f:
            for l, p in zip(L, P):
                s, ws = side(l), []
                if l["page"] != page:
                    page = l["page"]
                    me.fresh(l)
                    here = collections.Counter()
                me.next_line()
                for i, x in enumerate(p):
                    c, n_, first, last, marks, spot = sheet(code[s][x], s, x)
                    wt = n_
                    if kind != "any" and len(c) > 1:
                        a, b = start[s].get(k["start_tag"](l, i, ws[-1] if i else None), {}), end[s][i == len(p) - 1]
                        fit = np.array([a.get(q, 1) for q in first[0]])[first[1]] * np.array([b.get(q, 1) for q in last[0]])[last[1]]
                        wt = wt * (fit if rule == 1 else fit ** rule)
                    if kind == "habits" and len(c) > 1:
                        wt = wt * np.exp(np.clip(marks @ pull(me), -6, 6))
                    if (echo or again or recall or onpage) and len(c) > 1:
                        more = np.ones(len(c))
                        for q in past:
                            for w in kin(q):
                                if w in spot:
                                    more[spot[w]] += echo
                        for much, seen in ((again, collections.Counter(past)), (recall, after[ws[-1]] if ws else {}), (onpage, here)):
                            for w in seen if much else ():
                                if w in spot:
                                    more[spot[w]] += much * seen[w]
                        wt = wt * more
                    ws.append(r.choices(c, weights=wt.tolist())[0])
                    past.append(ws[-1])
                    here[ws[-1]] += 1
                    if len(ws) > 1:
                        after[ws[-2]][ws[-1]] += 1
                    me.step(ws[-1])
                f.write(f"<{l['locus']}>".ljust(18) + ("<%>" if l["ps"] == 1 else "") + ".".join(("<->" if q else "") + w for w, q in zip(ws, l["gb"])).replace(".<->", "<->") + ("<$>" if l["pe"] == 1 else "") + "\n")


def score(name):
    D = tune()
    m = D.measure((D.DIR / f"text/{name}.txt", 1))
    D.B.OUT = D.DIR / "text"
    m["pairs"] = D.B.rep_job((name, D.B.read(name)[0]))[1]
    return m


def tune():
    sys.path.insert(0, str(HERE))
    import importlib
    return importlib.import_module("drift-tune")


def score_both(name):
    D = tune()
    D.B.OUT = D.DIR / "text"
    return [D.measure((D.DIR / f"text/{name}.txt", odd)) for odd in (1, 0)], D.B.rep_job((name, D.B.read(name)[0]))[1]


def score_odd(name):
    D = tune()
    return D.measure((D.DIR / f"text/{name}.txt", 1))


def bibles(D):
    D.B.T.cut.__defaults__ = (60000,)
    real, texts = D.B.T.bible(sys.argv[1]), {}
    if set(SOURCES) - {"Latin", "Italian", "German"}:
        import meaning
        real = {"Bible, " + k: v[1] for k, v in meaning.texts().items()}
    for lang in SOURCES:
        ws = [w for w in (re.sub(r"[\W\d_]", "", w.lower()) for p in real["Bible, " + lang] for l in p for w in l) if w]
        texts[lang] = {c: pieces(ws, c) for c in ("k1", "letter", "pair", "syllable")}
    return texts


def race():
    import concurrent.futures as cf
    del sys.argv[1]
    global SOURCES
    SOURCES = {x: x for x in sys.argv.pop(6).split(",")} if len(sys.argv) > 6 else SOURCES
    D = tune()
    (D.DIR / "text").mkdir(parents=True, exist_ok=True)
    texts, log = bibles(D), D.DIR / "tried.jsonl"
    tried = [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []

    def make(jobs):
        run = []
        for w in range(10):
            f = D.DIR / f"plan{w}.json"
            f.write_text(json.dumps(dict(texts=texts, jobs=jobs[w::10])), encoding="utf-8")
            run.append(subprocess.Popen([sys.argv[3], "-X", "utf8", __file__, "write", str(D.DIR / "text"), str(f)], env={**os.environ, "PYTHONHASHSEED": "0"}))
        if any([p.wait() for p in run]):
            sys.exit("a writer stopped")

    def child(best, r):
        if len(best) < 4:
            return dict(alike=r.randrange(2), **{k: min(hi, max(lo, v * math.exp(r.gauss(0, .3 if k == "rule" else 1)))) for k, (lo, hi, v) in SET.items()})
        a, b = r.choice(best), r.choice(best)
        return dict(alike=r.choice((a, b))["alike"] if r.random() < .9 else r.randrange(2),
                    **{k: min(hi, max(lo, r.choice((a, b))[k] * math.exp(r.gauss(0, .1 if k == "rule" else .35)))) for k, (lo, hi, v) in SET.items()})

    with cf.ProcessPoolExecutor(10) as ex:
        true = [ex.submit(D.measure, (D.QUIM / "real.txt", odd)).result() for odd in (1, 0)]
        for rnd in range(len(tried) // (8 * len(KINDS)), int(sys.argv[4])):
            jobs, sets = [], []
            for kind, cut, j in KINDS:
                r = random.Random(f"{kind} {rnd}")
                mine = sorted((t for t in tried if t["kind"] == kind), key=lambda t: t["loss"])
                for i in range(8):
                    s = child([t["set"] for t in mine[:6]], r)
                    sets.append((kind, s))
                    jobs += [dict(name=f"r{len(sets)}_{b}", text=lang, cut=cut, alike=s["alike"], set=s, jumbled=j, seed=5000 + 300 * rnd + 3 * i + b) for b, lang in enumerate(SOURCES)]
            make(jobs)
            M = list(ex.map(score_odd, [j["name"] for j in jobs]))
            with open(log, "a", encoding="utf-8") as f:
                for i, (kind, s) in enumerate(sets):
                    t = dict(kind=kind, set=s, loss=st.mean(D.loss(m, true[0]) for m in M[3 * i:3 * i + 3]))
                    tried.append(t)
                    f.write(json.dumps(t) + "\n")
            print("round", rnd + 1, "|", " | ".join(f"{k} {min(t['loss'] for t in tried if t['kind'] == k):.2f}" for k, *_ in KINDS), flush=True)
        jobs, who = [], []
        for kind, cut, j in KINDS:
            for n, t in enumerate(sorted((t for t in tried if t["kind"] == kind), key=lambda t: t["loss"])[:3]):
                for b in range(12):
                    who.append((kind, n))
                    jobs.append(dict(name=f"f{len(who)}", text=list(SOURCES)[b % 3], cut=cut, alike=t["set"]["alike"], set=t["set"], jumbled=j, seed=900000 + b))
        make(jobs)
        M = list(ex.map(score_both, [j["name"] for j in jobs]))
    got = collections.defaultdict(list)
    for w, j, m in zip(who, jobs, M):
        got[w].append((D.loss(m[0][0], true[0]), D.loss(m[0][1], true[1]), m[1], j, m[0]))
    print("the two halves of the Voynich differ by", round(D.loss(true[1], true[0]), 2))
    out = []
    for (kind, n), v in got.items():
        a, b, c = ([x[i] for x in v] for i in range(3))
        by = {lang: st.mean((x[0] + x[1]) / 2 for x in v if x[3]["text"] == lang) for lang in SOURCES}
        out.append([kind, n + 1, len(v), *(f"{x:.3f}" for x in (st.mean(a), st.mean(b), st.stdev(a) / len(a) ** .5, st.mean(c), min(c), max(c), *by.values())), json.dumps({k: round(x, 3) for k, x in v[0][3]["set"].items()})])
        print(*out[-1], sep=" | ")
        off = sorted(((st.mean((x[4][0][k] - true[0][k]) / D.STEP[k] for x in v), k) for k in D.STEP), key=lambda t: -abs(t[0]))[:7]
        print("     furthest off, in steps:", ", ".join(f"{k} {o:+.1f}" for o, k in off))
    (D.grid.ROOT / sys.argv[5]).write_text("# written by tools/piece-codes.py race\nkind\tsetting\tbooks\todd\teven\todd_error\tpairs\tpairs_low\tpairs_high\t" + "\t".join(SOURCES) + "\tset\n" + "\n".join("\t".join(map(str, o)) for o in out) + "\n", encoding="utf-8", newline="\n")


def main():
    import concurrent.futures as cf
    D = tune()
    (D.DIR / "text").mkdir(parents=True, exist_ok=True)
    D.B.T.cut.__defaults__ = (60000,)
    real, texts = D.B.T.bible(sys.argv[1]), {}
    for lang, find in SOURCES.items():
        n = max((k for k in real if find in k), key=lambda k: sum(len(l) for p in real[k] for l in p))
        ws = [w for w in (re.sub(r"[\W\d_]", "", w.lower()) for p in real[n] for l in p for w in l) if w]
        texts[lang] = {c: pieces(ws, c) for c in CUTS}
        print(lang, "is", n, len(ws), "words,", {c: len(set(texts[lang][c])) for c in CUTS}, "different pieces", flush=True)
    jobs = [dict(name=f"c{i}", text=t, cut=c, alike=a, choice=h, jumbled=j, seed=700 + b) for i, (t, c, a, h, j, b) in enumerate(itertools.product(SOURCES, CUTS, (0, 1), CHOICES, (0, 1), range(SEEDS))) if c != "k1" or j]
    run = []
    for w in range(10):
        f = D.DIR / f"plan{w}.json"
        f.write_text(json.dumps(dict(texts=texts, jobs=jobs[w::10])), encoding="utf-8")
        run.append(subprocess.Popen([sys.argv[3], "-X", "utf8", __file__, "write", str(D.DIR / "text"), str(f)], env={**os.environ, "PYTHONHASHSEED": "0"}))
    if any([p.wait() for p in run]):
        sys.exit("a writer stopped")
    print("written", flush=True)
    with cf.ProcessPoolExecutor(10) as ex:
        true = ex.submit(D.measure, (D.QUIM / "real.txt", 1)).result()
        M = list(ex.map(score, [j["name"] for j in jobs]))
    got = collections.defaultdict(list)
    for j, m in zip(jobs, M):
        got[j["cut"], j["alike"], j["choice"], "jumbled" if j["jumbled"] else j["text"]].append(m)
    rows = []
    for key, ms in got.items():
        mean = {k: st.mean(m[k] for m in ms) for k in ms[0]}
        rows.append((st.mean(D.loss(m, true) for m in ms), key, mean, len(ms)))
    rows.sort(key=lambda t: t[0])
    show = ("joining", "two", "three", "long", "look", "near0", "near1", "near2", "near3", "same_e")
    print("Voynich".ljust(52), " ".join(f"{k} {true[k]:.3g}" for k in show))
    for s, key, m, n in rows:
        print(f"{s:6.2f}", " ".join(map(str, key)).ljust(36), f"pairs {m['pairs']:+.3f} |", " ".join(f"{k} {m[k]:.3g}" for k in show))
    cols = [*D.STEP, "pairs"]
    (D.grid.ROOT / OUT).write_text("# written by tools/piece-codes.py\ncut\talike\tchoice\ttext\tbooks\tscore\t" + "\t".join(cols) + "\n" + "\n".join("\t".join([*map(str, key), str(n), f"{s:.3f}", *(f"{m[c]:.4g}" for c in cols)]) for s, key, m, n in rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    write(*sys.argv[2:4]) if sys.argv[1] == "write" else race() if sys.argv[1] == "race" else main()
