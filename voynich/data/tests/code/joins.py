"""How much does the last letter of a word tell you about the first letter of the next? In bits, less the mean of 20 shuffles; inside lines,
and from the last word of a line to the first of the next. The first 8,000 pairs of each text; line breaks: all there are, same page.
Texts without real line breaks (all but the Voynich and the methods written on its lines) are cut every 8 words. Writes meaning/joins.tsv.

    python voynich/tools/joins.py FOLDER     FOLDER/bible/x holds github.com/christos-c/bible-corpus
"""
import collections, concurrent.futures as cf, math, pathlib, random, re, statistics as st, sys, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import meaning as M
SEED = 20261222


def mi(Q):
    n, a, b = len(Q), collections.Counter(x for x, _ in Q), collections.Counter(y for _, y in Q)
    return sum(c / n * math.log2(c * n / (a[x] * b[y])) for (x, y), c in collections.Counter(Q).items())


def tie(Q, r):
    if len(Q) < 100:
        return ""
    x, b, z = [q[0] for q in Q], [q[1] for q in Q], []
    for _ in range(20):
        r.shuffle(b); z.append(mi(list(zip(x, b))))
    return mi(Q) - st.mean(z)


def score(job):
    name, kind, pages = job
    r = random.Random(SEED)
    I = [(a[-1], b[0]) for p in pages for l in p for a, b in zip(l, l[1:])]
    X = [(a[-1][-1], b[0][0]) for p in pages for a, b in zip(p, p[1:]) if a and b]
    return {"text": name, "kind": kind, "pairs": min(len(I), 8000), "inside": tie(I[:8000], r), "line_breaks": len(X[:3000]), "across": tie(X[:3000], r), "inside_same_count": tie(r.sample(I, min(len(I), len(X[:3000]))), r)}


if __name__ == "__main__":
    jobs = [(k, kind, pages) for k, (kind, pages) in M.texts().items()]
    for f in sorted((pathlib.Path(sys.argv[1]) / "bible" / "x").rglob("*.xml")):
        if f.stem in ("Thai", "Japanese", "Chinese"):
            continue
        v = re.findall(r"<seg id=.b\.(\w+)\.[^>]*>([^<]*)<", f.read_text(encoding="utf-8", errors="replace"))
        i = next((i for i, (b, _) in enumerate(v) if b == "MAR"), 0)
        t = unicodedata.normalize("NFC", " ".join(x for _, x in v[i:])).lower()
        ws = "".join(c if unicodedata.category(c)[0] in "LM" else " " for c in t).split()[:25662]
        jobs.append(("Bible, " + f.stem, "language", [[ws[i:i + 8] for i in range(0, len(ws), 8)]]))
    with cf.ProcessPoolExecutor(16) as ex:
        rows = list(ex.map(score, jobs))
    out = M.OUT / "joins.tsv"
    M.write_tsv(out, rows, list(rows[0]))
    out.write_text(out.read_text(encoding="utf-8").replace("tools/meaning.py --run, seed %d" % M.SEED, "tools/joins.py, seed %d" % SEED, 1), encoding="utf-8", newline="\n")
    for kind in ("voynich", "broken", "method", "language", "made-up"):
        R = sorted((r for r in rows if r["kind"] == kind and r["inside"] != ""), key=lambda r: -r["inside"])
        print(kind, len(R), "middle", round(st.median(r["inside"] for r in R), 3))
        for r in R[:9]:
            print("   ", r["text"][:44].ljust(45), r["pairs"], round(r["inside"], 3), "| line break", r["across"] if r["across"] == "" else round(r["across"], 3), "inside, same count", r["inside_same_count"] if r["inside_same_count"] == "" else round(r["inside_same_count"], 3))
