"""Do long words sit near long words for a reason other than look-alikes? The correlation of the lengths of neighboring words,
as written and with every pair that is the same word or one letter off (or two off) left out, less the same thing with the words
shuffled (mean of 20). Pages: pairs inside a line of the text as cut; Bibles: running words. Writes meaning/long-words.tsv.

    python -I voynich/tools/long-words.py FOLDER     FOLDER/bible/x holds github.com/christos-c/bible-corpus
"""
import concurrent.futures as cf, pathlib, random, re, statistics as st, sys, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import meaning as M

SEED, WORDS = 20261222, 12000
UNSPACED = {"Thai", "Japanese", "Chinese"}


def off(a, b, most=2):
    if abs(len(a) - len(b)) > most:
        return most + 1
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q = [i]
        for j, y in enumerate(b, 1):
            q.append(min(p[j] + 1, q[-1] + 1, p[j - 1] + (x != y)))
        p = q
    return p[-1]


def corr(P):
    if len(P) < 30:
        return 0.0
    a, b = [len(x) for x, _ in P], [len(y) for _, y in P]
    ma, mb = st.mean(a), st.mean(b)
    d = (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** .5
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / d if d else 0.0


def three(P):
    D = [off(a, b) for a, b in P]
    return [corr([p for p, d in zip(P, D) if d > n]) for n in (-1, 1, 2)]


def score(job):
    name, kind, lines = job
    keep, n = [], 0
    for l in lines:
        if n >= WORDS:
            break
        keep.append(l); n += len(l)
    real = three([p for l in keep for p in zip(l, l[1:])])
    ws, r, null = [w for l in keep for w in l], random.Random(SEED), []
    for _ in range(20):
        r.shuffle(ws); it = iter(ws); null.append(three([p for l in [[next(it) for _ in l] for l in keep] for p in zip(l, l[1:])]))
    m = [st.mean(x) for x in zip(*null)]
    return {"text": name, "kind": kind, "words": n, **{f"{k}": v for k, v in zip(("all", "not_one_off", "not_two_off"), (a - b for a, b in zip(real, m)))},
            "highest_shuffle_not_one_off": max(x[1] for x in null) - m[1]}


if __name__ == "__main__":
    jobs = [(k, kind, [l for p in pages for l in p]) for k, (kind, pages) in M.texts().items()]
    for f in sorted((pathlib.Path(sys.argv[1]) / "bible" / "x").rglob("*.xml")):
        if f.stem in UNSPACED:
            continue
        v = re.findall(r"<seg id=.b\.(\w+)\.[^>]*>([^<]*)<", f.read_text(encoding="utf-8", errors="replace"))
        i = next((i for i, (b, _) in enumerate(v) if b == "MAR"), 0)
        t = unicodedata.normalize("NFC", " ".join(x for _, x in v[i:i + 4000])).lower()
        ws = "".join(c if unicodedata.category(c)[0] in "LM" else " " for c in t).split()[:WORDS]
        jobs.append(("Bible, " + f.stem, "language", [ws[i:i + 8] for i in range(0, len(ws), 8)]))
    with cf.ProcessPoolExecutor(16) as ex:
        rows = list(ex.map(score, jobs))
    out = M.OUT / "long-words.tsv"
    M.write_tsv(out, rows, list(rows[0]))
    out.write_text(out.read_text(encoding="utf-8").replace("tools/meaning.py --run, seed %d" % M.SEED, "tools/long-words.py, seed %d" % SEED, 1), encoding="utf-8", newline="\n")
    for kind in ("voynich", "broken", "method", "language", "made-up"):
        R = sorted((r for r in rows if r["kind"] == kind), key=lambda r: -r["not_one_off"])
        print(kind, len(R), "middle", round(st.median(r["not_one_off"] for r in R), 3))
        for r in R[:7]:
            print("   ", r["text"][:44].ljust(45), r["words"], *(f"{r[k]:+.3f}" for k in ("all", "not_one_off", "not_two_off", "highest_shuffle_not_one_off")))
