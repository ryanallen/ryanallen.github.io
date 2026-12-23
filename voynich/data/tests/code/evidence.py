"""Write every try behind the site's results, for evidence.html, where a reader can look at all of them.

    python voynich/tools/evidence.py FOLDER [NAME ...]     FOLDER as in texts_all.py; with names, only those tables

Tables go to web/site/data/tests/NAME.tsv, with column names a stranger can read, and the programs that made them to web/site/data/tests/code/.
The ways to pair sheets aren't saved: evidence.js works each one out from data/plant-lines.tsv and data/plant-greens.tsv, by its number.

  line-texts    the link between words, inside lines and across the line break, in every text with real lines
  all-texts     the same link inside lines in every text, with and without real lines
  first-words   first and third words of a line that are a known word with a letter in front, in every text with real lines
  q-words       every word found with and without q, and what the word before it ends in
  q-texts       the first letter that comes and goes most, in every text
  repeats       the phrases that come back with a small change
  repeats-random  the same search in each of the 20 random orders, with every phrase it found
  positions     where the green sits on the front and back of every leaf
  strokes       letters by the pen stroke they start with
"""
import collections, csv, importlib, pathlib, random, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid, texts_all as T
J = importlib.import_module("joins")
ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT / "web/site/data"
OUT = SITE / "tests"
F = sys.argv[1]
WAYS = {"Voynich (development pages)": "Voynich", "Voynich, Currier A": "Voynich, pages written the first way", "Voynich, Currier B": "Voynich, pages written the second way",
        "Voynich, all working pages": "Voynich", "Voynich, words shuffled within each page": "Voynich, words mixed up on each page",
        "Voynich, words shuffled across the text": "Voynich, words mixed up across the book"}
KIND = {"voynich": "Voynich", "language": "real language", "method": "code or computer fake", "made-up": "made up by a person", "broken": "Voynich, mixed up"}
CODE = dict(zip(("line-texts", "all-texts", "first-words", "q-words", "q-texts", "repeats", "repeats-random", "positions", "strokes"),
                ("evidence.py", "joins.py", "evidence.py", "evidence.py", "movable-letters.py", "near-repeats.py", "near-repeats.py", "evidence.py", "strokes.py")))


def rows(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t"))


def save(name, R):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"{name}.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(R[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(R)
    print(name, len(R), "rows")


def lined():
    """{text: (kind, pages)} for the texts whose lines are the scribe's or the poet's."""
    out = {"Voynich": ("Voynich", T.pages(T.copy("ZL"))), "Voynich, a second typed copy (Takahashi)": ("Voynich", T.pages(T.copy("IT")))}
    for k, p in T.rem(F).items():
        out[k[2:]] = ("medieval German poem" if k[0] == "V" else "medieval German, not a poem", p)
    verse = importlib.import_module("more-texts").tibetan()[1]
    out["Tibetan verse, five books"] = ("old Tibetan verse", verse)
    return out


def line_texts():
    R = []
    for name, (kind, P) in lined().items():
        r = random.Random(8)
        I = [(a[-1], b[0]) for p in P for l in p for a, b in zip(l, l[1:])]
        X = [(a[-1][-1], b[0][0]) for p in P for a, b in zip(p, p[1:]) if a and b]
        if min(len(I), len(X)) < 100:
            continue
        k = min(len(I), len(X))
        i, x = st.mean(J.tie(r.sample(I, k), r) for _ in range(5)), J.tie(X, r)
        R.append({"Text": name, "Kind": kind, "Line breaks counted": len(X), "Link inside a line": f"{i:.3f}", "Link across the line break": f"{x:.3f}",
                  "How much is left (%)": round(100 * x / i) if i > .02 else ""})
    R.sort(key=lambda q: (q["How much is left (%)"] == "", q["How much is left (%)"]))
    save("line-texts", R)
    for kind in sorted({q["Kind"] for q in R}):
        v = [q["How much is left (%)"] for q in R if q["Kind"] == kind and q["How much is left (%)"] != ""]
        print("   ", kind, len(v), "middle", st.median(v), "lowest", min(v), "highest", max(v))


def all_texts():
    save("all-texts", sorted(({"Text": WAYS.get(q["text"], q["text"]), "Kind": KIND[q["kind"]], "Pairs of words": q["pairs"], "Link inside a line": f"{float(q['inside']):.3f}"}
                              for q in rows(ROOT / "meaning/joins.tsv") if q["inside"]), key=lambda q: -float(q["Link inside a line"])))


def first_words():
    R = []
    for name, (kind, P) in lined().items():
        if "Tibetan" in name:
            continue
        whole = collections.Counter(w for p in P for l in p for w in l[1:])
        skip = kind == "Voynich"
        a = [l[0] for p in P for i, l in enumerate(p) if len(l) > 3 and (i or not skip) and len(l[0]) > 3]
        b = [l[2] for p in P for i, l in enumerate(p) if len(l) > 3 and (i or not skip) and len(l[2]) > 3]
        hit = [w for w in a if not whole[w] and whole[w[1:]] >= 2]
        R.append({"Text": name, "Kind": kind, "First words checked": len(a), "Known word with a letter in front (%)": f"{100 * len(hit) / len(a):.1f}",
                  "Third words, the same (%)": f"{100 * sum(whole[w] == 1 and whole[w[1:]] >= 2 for w in b) / len(b):.1f}", "Every first word it found": " ".join(hit)})
    save("first-words", sorted(R, key=lambda q: -float(q["Known word with a letter in front (%)"])))
    g = [float(q["Known word with a letter in front (%)"]) for q in R if "German" in q["Kind"]]
    print("    German", len(g), "middle", st.median(g), "highest", max(g), "Voynich", [q["Known word with a letter in front (%)"] for q in R if q["Kind"] == "Voynich"])


def q_words():
    import meaning as M
    P = [(a[-1], b) for p in M.texts()["Voynich (development pages)"][1] for l in p for a, b in zip(l, l[1:])]
    n = collections.Counter(b for _, b in P)
    both = sorted((w for w in n if n[w] >= 10 and n["q" + w] >= 10), key=lambda w: -n[w] - n["q" + w])
    R, tot = [], collections.defaultdict(lambda: [0, 0])
    for w in both:
        q = {"Word": w, "With q": "q" + w, "Times without q": n[w], "Times with q": n["q" + w]}
        rest = [0, 0]
        for e in "ylnr":
            y, a = sum(x == e and b == "q" + w for x, b in P), sum(x == e and b in (w, "q" + w) for x, b in P)
            tot[e][0] += y
            tot[e][1] += a
            if e != "y":
                rest = [rest[0] + y, rest[1] + a]
            q[f"After {e}: has q"] = f"{y} of {a}"
        up = q["After y: has q"].split(" of ")
        q["More often after y?"] = "yes" if int(up[0]) / max(1, int(up[1])) > rest[0] / max(1, rest[1]) else "no"
        R.append(q)
    save("q-words", R)
    print("   ", {e: f"{a / b:.0%} of {b}" for e, (a, b) in tot.items()}, collections.Counter(q["More often after y?"] for q in R))


def q_texts():
    save("q-texts", [{"Text": WAYS.get(q["text"], q["text"]), "Kind": KIND[q["kind"]], "Letter": q["letter"] or "none", "Words with and without it": q["word_pairs"],
                      "Places counted": q["places"], "How much the word before decides": f"{float(q['bits']):.3f}", "Highest by luck": f"{float(q['chance']):.3f}", "Some of the words": q["examples"]}
                     for q in rows(ROOT / "meaning/movable-letters.tsv")])


def show(a, b, d, al):
    return {"Place": a[1], "Words": " ".join(a[3]), "Other place": b[1], "Other words": " ".join(b[3]), "Letters changed": d}


def repeats():
    N = importlib.import_module("near-repeats")
    lines, meta = N.dev_lines()
    save("repeats", [show(*q) for q in sorted(N.find(lines), key=lambda q: q[2])])
    rng, R = random.Random(N.SEED), []
    for i in range(N.SHUFFLES):
        found = N.find(N.shuffled_lines(meta, rng))
        R += [{"Random order": i + 1, "Found in it": len(found), **show(*q)} for q in found] or [{"Random order": i + 1, "Found in it": 0}]
    save("repeats-random", [dict({k: "" for k in R[0]}, **q) if len(q) > 2 else {**{k: "" for k in max(R, key=len)}, **q} for q in R])
    c = [next(q["Found in it"] for q in R if q["Random order"] == i + 1) for i in range(N.SHUFFLES)]
    print("    each random order", c, "average", st.mean(c), "most", max(c))


def positions():
    P, R = {q["page"]: q for q in rows(SITE / "plant-position.tsv")}, []
    for page, q in P.items():
        back = page[:-1] + "v"
        if page[-1] != "r" or back not in P:
            continue
        a, b = float(q["position_percent"] or 0), float(P[back]["position_percent"] or 0)
        few = min(float(q["green_pixels"]), float(P[back]["green_pixels"])) < 500
        R.append({"Front": page, "Green on the front (% across)": f"{a:.0f}", "Back": back, "Green on the back (% across)": f"{b:.0f}", "Difference": f"{b - a:+.1f}",
                  "Result": "too little green" if few else "farther right on the back" if b - a > 5 else "farther left on the back" if b - a < -5 else "too close to call",
                  "Photo of the front": q["photo"], "Photo of the back": P[back]["photo"]})
    save("positions", R)
    print("   ", collections.Counter(q["Result"] for q in R))


def strokes():
    pct = lambda v: f"{100 * float(v):.1f}"
    save("strokes", [{"Text": WAYS.get(q["text"], q["text"]), "Letters counted": q["letters"], "Start with a curve (%)": pct(q["c-curve"]), "Start with a straight line (%)": pct(q["i-stroke"]),
                      "Tall (%)": pct(q["tall"]), "Other (%)": pct(q["other"])} for q in rows(ROOT / "strokes/letters.tsv")])


def code():
    to = OUT / "code"
    to.mkdir(parents=True, exist_ok=True)
    need, todo = set(), [*CODE.values(), "evidence.py", "plant-greens.py", "more-texts.py", "meaning.py"]
    while todo:  # a program and the programs it uses
        n = todo.pop()
        if n in need or not (ROOT / "tools" / n).exists():
            continue
        need.add(n)
        t = (ROOT / "tools" / n).read_text(encoding="utf-8")
        todo += [m + ".py" for m in re.findall(r"import_module\(\"([\w-]+)\"\)", t)]
        for line in re.findall(r"(?m)^\s*import ([^#\n]+)", t):
            todo += [w.split()[0] + ".py" for w in re.split(r"[,;]", line) if w.split()]
    for n in need:
        (to / n).write_bytes((ROOT / "tools" / n).read_bytes().replace(b"\r\n", b"\n"))
    print("code", len(need), "programs")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    make = {"line-texts": line_texts, "all-texts": all_texts, "first-words": first_words, "q-words": q_words, "q-texts": q_texts, "repeats": repeats, "positions": positions, "strokes": strokes}
    for n in sys.argv[2:] or make:
        make[n]()
    code()
