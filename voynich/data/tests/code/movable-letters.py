"""Which texts have a first letter that comes and goes with the word before, the way q does in the Voynich? For every letter c with 20 or more words found
both as W and cW, 10 times each: How much does the last letter of the word before tell about whether c is there (bits), less the mean when
the words before are shuffled among the same W/cW pair? Up to 25,662 words each. Writes meaning/movable-letters.tsv.

    python voynich/tools/movable-letters.py FOLDER     FOLDER/bible/x holds github.com/christos-c/bible-corpus, FOLDER/ud Universal Dependencies
    python voynich/tools/movable-letters.py FOLDER --ends     letters that come and go at the end of a word (words print backward)"""
import collections, concurrent.futures as cf, importlib, math, pathlib, random, re, statistics as st, sys, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import meaning as M
mi = importlib.import_module("joins").mi


def score(job):
    name, kind, pages = job; r = random.Random(9); P = []; left = 25662
    for p in pages:
        for l in p:
            if left <= 0: break
            left -= len(l); P += [(a[-1], b) for a, b in zip(l, l[1:])]
    n = collections.Counter(b for _, b in P); best = None
    for c in {w[0] for w in n}:
        both = {w for w in n if n[w] >= 10 and n.get(c + w, 0) >= 10}
        if len(both) < 20: continue  # fewer are mostly unrelated short words, like a and ta
        g = collections.defaultdict(list)
        for a, b in P:
            if b in both: g[b].append((a, 0))
            if b[0] == c and b[1:] in both: g[b[1:]].append((a, 1))
        f = lambda s: mi([q for v in g.values() for q in ((lambda x, y: (r.shuffle(x), list(zip(x, y)))[1])([a for a, _ in v], [y for _, y in v]) if s else v)])
        z = [f(1) for _ in range(30)]; t = f(0) - st.mean(z); k = sum(map(len, g.values()))
        if best is None or t > best["bits"]: best = {"text": name, "kind": kind, "letter": c, "word_pairs": len(both), "places": k, "share_of_words": k / len(P), "bits": t, "chance": max(z) - st.mean(z), "examples": " ".join(sorted(both, key=lambda w: -min(n[w], n[c + w]))[:6])}
    return best or {"text": name, "kind": kind, "letter": "", "word_pairs": 0, "places": 0, "share_of_words": 0, "bits": 0, "chance": 0, "examples": ""}


if __name__ == "__main__":
    jobs = [(k, kind, pages) for k, (kind, pages) in M.texts().items() if kind != "made-up"]
    for f in sorted((pathlib.Path(sys.argv[1]) / "bible" / "x").rglob("*.xml")):
        if f.stem in ("Thai", "Japanese", "Chinese"): continue
        v = re.findall(r"<seg id=.b\.(\w+)\.[^>]*>([^<]*)<", f.read_text(encoding="utf-8", errors="replace")); i = next((i for i, (b, _) in enumerate(v) if b == "MAR"), 0)
        t = unicodedata.normalize("NFC", " ".join(x for _, x in v[i:])).lower(); ws = "".join(c if unicodedata.category(c)[0] in "LM" else " " for c in t).split()[:25662]; jobs.append(("Bible, " + f.stem, "language", [[ws]]))
    U = collections.defaultdict(list)
    for f in sorted((pathlib.Path(sys.argv[1]) / "ud").glob("*.conllu")):
        for x in re.findall(r"(?m)^# text = (.*)$", f.read_text(encoding="utf-8")):
            x = unicodedata.normalize("NFC", x).lower(); w = "".join(c if unicodedata.category(c)[0] in "LM" else " " for c in x).split()
            if len(w) > 1: U[f.name.split("--")[0][3:]].append(w)
    jobs += [("Treebank, " + k, "language", [v]) for k, v in U.items()]
    if "--ends" in sys.argv:  # letters that come and go at the end, by the first letter of the next word: every line read backward
        jobs = [(a, b, [[[w[::-1] for w in reversed(l)] for l in p] for p in c]) for a, b, c in jobs]
    with cf.ProcessPoolExecutor(16) as ex: rows = sorted(ex.map(score, jobs), key=lambda q: -q["bits"])
    out = M.OUT / ("movable-ends.tsv" if "--ends" in sys.argv else "movable-letters.tsv"); M.write_tsv(out, rows, list(rows[0])); out.write_text(out.read_text(encoding="utf-8").replace("tools/meaning.py --run, seed %d" % M.SEED, "tools/movable-letters.py, seed 9", 1), encoding="utf-8", newline="\n")
    for q in rows[:22] + [q for q in rows[22:] if q["kind"] != "language"]: print(q["text"][:40].ljust(41), q["kind"][:8].ljust(9), repr(q["letter"]), "pairs", q["word_pairs"], "places", q["places"], format(q["share_of_words"], ".0%"), "bits", round(q["bits"], 3), "chance", round(q["chance"], 3), "|", q["examples"])
