"""Is the Voynich text meaningful, or made up? Tests of meaning run on the Voynich beside real languages, text made
by a method, text people made up by hand, and the Voynich with its meaning broken on purpose.

The yardstick is Gaskell and Bowern, "Gibberish after all?" (2022): 42 volunteers' made-up text, measured against
real texts on 42 measures. Their code and samples (github.com/danielgaskell/voynich) carry no license, so they are
downloaded into sources/gaskell-bowern/data/ (gitignored) by --fetch, run there unchanged, and only the numbers this
study measures are kept and shown. Their script imports Moran's I from esda, which does not load on this machine; the
one formula it uses, Moran's I on a chain with row-standardized weights, is supplied in its place.

The five kinds of text:
  voynich   the development pages, paragraph text, in EVA; whole and by Currier language
  language  the 13 real-language corpora of the language comparisons (fingerprint.py)
  method    text made by a method, as the candidate tests ran it (runs/G1 Rugg's grille, G2 and G5 the wheels,
            C1 the Naibbe cipher, C2 Timm and Schinner's self-citation), and a substitution cipher of Latin (F1)
  made-up   Gaskell and Bowern's 38 transcribed samples of made-up text
  broken    the Voynich with its words shuffled within each page, and across the whole text

The tests:
  measures  their 42 measures (their stats.py, seeded) and a random forest trained on their own meaningful and
            made-up rows, giving each text a probability of being made up; their result reproduced first
  long      word-length autocorrelation over the whole text, repeated word pairs, and letter serial correlation
  topics    Montemurro and Zanette's topic words (anchors.py's mz_scores) on pages of the Voynich's page lengths
  pictures  whether the pages a word stands on share what is drawn more than pages shuffled within their section

    python -I voynich/tools/meaning.py --fetch         download and unpack their repository, checked by SHA-256
    python -I voynich/tools/meaning.py --reproduce     their measures on their samples, against their published rows
    python -I voynich/tools/meaning.py --run           every test on every text, into meaning/*.tsv
    python -I voynich/tools/meaning.py --web           web/site/data/meaning.json
    python -I voynich/tools/meaning.py --check
    python -I voynich/tools/meaning.py --self-test
"""

import argparse
import collections
import contextlib
import csv
import io
import json
import math
import os
import pathlib
import random
import runpy
import shutil
import statistics
import sys
import tempfile
import types
import urllib.request
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
GB = ROOT / "sources" / "gaskell-bowern" / "data"
REPO_ZIP = "https://codeload.github.com/danielgaskell/voynich/zip/refs/heads/main"
REPO_SHA = "37215e0792a393322fc30e0a8c5a6ac9c364f709a31200fba5c3ac68a7d551f9"
REPO = GB / "repo" / "voynich-main"
OUT = ROOT / "meaning"
SEED = 20261116
MEASURES = ["wordlen_mean", "wordlen_std", "wordlen_skew", "wordlen_unique_mean", "wordlen_unique_std", "wordlen_unique_skew",
            "wordlen_autocorr", "wordunique_mean", "wordunique_std", "wordunique_skew", "wordchange_mean", "wordchange_std",
            "wordchange_skew", "worddist_max", "worddist_shape", "wordbias_mean", "wordbias_std", "wordbias_skew",
            "wordbias_lines_mean", "wordbias_lines_std", "wordbias_lines_skew", "chardist_max", "chardist_shape",
            "ngramdist_max", "ngramdist_shape", "charbias_mean", "charbias_std", "charbias_skew", "charbias_words_mean",
            "charbias_words_std", "charbias_words_skew", "unique_words", "repeated_words", "tripled_words", "unique_chars",
            "repeated_chars", "tripled_chars", "unique_ngrams", "entropy", "compression", "zipf", "flipped_pairs"]
KINDS = ["voynich", "language", "method", "made-up", "broken"]


# ---- their data and their script -------------------------------------------------------------------------

def fetch():
    GB.mkdir(parents=True, exist_ok=True)
    z = GB / "repo.zip"
    if not z.exists():
        urllib.request.urlretrieve(REPO_ZIP, z)
    import hashlib
    got = hashlib.sha256(z.read_bytes()).hexdigest()
    if got != REPO_SHA:
        raise SystemExit(f"repo.zip SHA-256 {got}, not {REPO_SHA}")
    with zipfile.ZipFile(z) as f:
        f.extractall(GB / "repo")
    for name in ("gibberish_transcriptions", "meaningful", "voynichese"):
        with zipfile.ZipFile(REPO / "data" / f"{name}.zip") as f:
            f.extractall(GB / "texts" / name)
    return got


def moran_shim():
    """esda.Moran and libpysal's lat2W as their script uses them: Moran's I of a sequence on a chain, each value's
    neighbors the one before and after, weights row-standardized (esda's default)."""
    esda = types.ModuleType("esda")
    lib = types.ModuleType("libpysal")
    weights = types.ModuleType("libpysal.weights")
    util = types.ModuleType("libpysal.weights.util")

    def lat2W(nrows, ncols=1, **kw):
        return nrows * ncols

    class Moran:
        def __init__(self, y, w):
            self.I = moran_chain(list(y))
    esda.Moran = Moran
    util.lat2W = lat2W
    lib.weights = weights
    weights.util = util
    return {"esda": esda, "libpysal": lib, "libpysal.weights": weights, "libpysal.weights.util": util}


def moran_chain(y):
    n = len(y)
    if n < 2:
        return 0.0
    m = sum(y) / n
    z = [v - m for v in y]
    den = sum(v * v for v in z)
    if not den:
        return 0.0
    num = 0.0
    for i in range(n):
        nb = [z[j] for j in (i - 1, i + 1) if 0 <= j < n]
        num += z[i] * sum(nb) / len(nb)
    return num / den


def run_stats(texts, seed=SEED):
    """Their stats.py, unchanged, over {name: [line, ...]}; names are "Class - title". -> {name: {measure: value}}"""
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "in" / "Cleaned").mkdir(parents=True)
        files = []
        for name, lines in texts.items():
            p = d / "in" / f"{name}.txt"
            p.write_text("\n".join(lines) + "\n", encoding="utf-8")
            files.append(str(p))
        saved = {k: sys.modules.get(k) for k in ("esda", "libpysal", "libpysal.weights", "libpysal.weights.util")}
        sys.modules.update(moran_shim())
        argv, cwd = sys.argv, os.getcwd()
        try:
            os.chdir(d)
            sys.argv = ["stats.py"] + files
            random.seed(seed)
            import numpy
            numpy.random.seed(seed % 2 ** 32)
            with contextlib.redirect_stdout(io.StringIO()):
                runpy.run_path(str(REPO / "stats.py"), run_name="__main__")
            with open(d / "metrics.csv", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
        finally:
            os.chdir(cwd)
            sys.argv = argv
            for k, v in saved.items():
                if v is None:
                    sys.modules.pop(k, None)
                else:
                    sys.modules[k] = v
    return {r["text"]: {m: float(r[m]) for m in MEASURES} for r in rows}


def published():
    with open(REPO / "results" / "metrics_paperv1.csv", encoding="utf-8") as f:
        return {r["text"]: {m: float(r[m]) for m in MEASURES} for r in csv.DictReader(f)}


def their_class(name):
    return "made-up" if name.startswith("Gibberish") else ("voynich" if name.startswith("Voynichese") else "language")


def forest(rows, seed=SEED):
    """A random forest on their published meaningful and made-up rows (not the Voynich's)."""
    from sklearn.ensemble import RandomForestClassifier
    names = [n for n in rows if their_class(n) != "voynich"]
    X = [[finite(rows[n][m]) for m in MEASURES] for n in names]
    y = [their_class(n) == "made-up" for n in names]
    rf = RandomForestClassifier(n_estimators=500, random_state=seed % 2 ** 31, class_weight="balanced")
    rf.fit(X, y)
    return rf


def finite(v):
    """A measure as the classifier takes it: a skew their script leaves undefined (NaN, every value the same) is 0."""
    return v if isinstance(v, float) and math.isfinite(v) else 0.0


def p_madeup(rf, vals):
    return float(rf.predict_proba([[finite(vals[m]) for m in MEASURES]])[0][list(rf.classes_).index(True)])


def read_texts(folder):
    out = {}
    for p in sorted(folder.rglob("*.txt")):
        if "Cleaned" in p.parts:
            continue
        out[p.stem] = p.read_text(encoding="utf-8", errors="replace").splitlines()
    return out


def reproduce(sample_languages=8):
    """Their measures on their own made-up samples, Voynich transcriptions and a sample of their real texts, against
    their published rows: each measure's rank correlation across texts, and the forest's verdict on the Voynich."""
    pub = published()
    texts = {}
    texts.update(read_texts(GB / "texts" / "gibberish_transcriptions"))
    texts.update(read_texts(GB / "texts" / "voynichese"))
    langs = read_texts(GB / "texts" / "meaningful")
    for n in sorted(langs)[:: max(1, len(langs) // sample_languages)][:sample_languages]:
        texts[n] = langs[n]
    ours = run_stats(texts)
    from scipy.stats import spearmanr
    rows = []
    common = [n for n in ours if n in pub]
    for m in MEASURES:
        a, b = [ours[n][m] for n in common], [pub[n][m] for n in common]
        rho = spearmanr(a, b).correlation if len(set(a)) > 1 and len(set(b)) > 1 else 1.0
        rows.append({"measure": m, "texts": len(common), "rank_correlation": f"{rho:.3f}"})
    rf = forest(pub)
    voy = {n: p_madeup(rf, pub[n]) for n in pub if their_class(n) == "voynich"}
    voy_ours = {n: p_madeup(rf, ours[n]) for n in ours if their_class(n) == "voynich"}
    return rows, voy, voy_ours, rf


# ---- the texts -----------------------------------------------------------------------------------------

def voynich_pages():
    """[(page, currier, section, [[words of a line], ...])] for the development pages' paragraph lines, in book order."""
    import grid
    pages = collections.OrderedDict()
    for l in grid.read_voynich():
        if l["unit"] != "P" or l.get("sequence"):
            continue
        ws = grid.words_of(l["body"], False)
        if ws:
            pages.setdefault(l["page"], {"currier": l["currier"], "section": l["section"], "lines": []})["lines"].append(ws)
    return [(p, v["currier"], v["section"], v["lines"]) for p, v in pages.items()]


def cut_like(words, sizes, width=8):
    """A word stream cut into pages of the given word counts (cycled) and lines of `width` words."""
    out, i, k = [], 0, 0
    while i < len(words):
        n = sizes[k % len(sizes)]
        page = words[i:i + n]
        out.append([page[j:j + width] for j in range(0, len(page), width)])
        i += n
        k += 1
    return out


def texts(rng_seed=SEED):
    """{name: (kind, [page: [line: [words]]])}"""
    import fingerprint as fp
    import grid
    vp = voynich_pages()
    sizes = [sum(len(l) for l in ls) for _, _, _, ls in vp]
    out = {"Voynich (development pages)": ("voynich", [ls for *_, ls in vp]),
           "Voynich, Currier A": ("voynich", [ls for _, c, _, ls in vp if c == "A"]),
           "Voynich, Currier B": ("voynich", [ls for _, c, _, ls in vp if c == "B"])}
    for name in fp.CORPORA:
        ls = fp.read_corpus(name)
        words = [w for l in ls for w in grid.words_of(l["body"], False)][:40000]
        out[name] = ("method" if name == CODE_TWICE else "language", cut_like(words, sizes))
    import candidates as cd
    frame = [l for l in cd.voynich_reference()[2] if grid.words_of(l["body"], False)]
    for exp, title in (("G1", "Rugg's grille"), ("G2", "three-ring wheels, random"), ("G5", "three-ring wheels, a vocabulary"),
                       ("C1", "the Naibbe cipher"), ("C2", "self-citation (Timm and Schinner)"), ("F1", "Latin, letter substitution")):
        f = ROOT / "runs" / f"{exp}.txt"
        if not f.exists():
            continue
        pages = collections.OrderedDict()
        for l, body in zip(frame, f.read_text(encoding="utf-8").splitlines()):
            pages.setdefault(l["page"], []).append([w for w in body.split(".") if w])
        out[f"{title} ({exp})"] = ("method", list(pages.values()))
    rng = random.Random(rng_seed)
    within = []
    for *_, ls in vp:
        ws = [w for l in ls for w in l]
        rng.shuffle(ws)
        it = iter(ws)
        within.append([[next(it) for _ in l] for l in ls])
    out["Voynich, words shuffled within each page"] = ("broken", within)
    allw = [w for *_, ls in vp for l in ls for w in l]
    rng.shuffle(allw)
    it = iter(allw)
    out["Voynich, words shuffled across the text"] = ("broken", [[[next(it) for _ in l] for l in ls] for *_, ls in vp])
    for name, lines in read_texts(GB / "texts" / "gibberish_transcriptions").items():
        page = [l.split() for l in lines if l.split()]
        out[name.replace("Gibberish - ", "Made up by hand, ")] = ("made-up", [page])
    import filler
    out["Lorem ipsum"] = ("method", cut_like(filler.lorem(sum(sizes)), sizes))
    return out


def as_lines(pages):
    return [" ".join(l) for p in pages for l in p if l]


# ---- the long-range tests ------------------------------------------------------------------------------

def long_range(pages):
    words = [w for p in pages for l in p for w in l]
    lens = [len(w) for w in words]
    ac = moran_chain(lens[:20000])
    pairs = list(zip(words, words[1:]))[:20000]
    pc = collections.Counter(pairs)
    rep_pairs = sum(1 for p in pairs if pc[p] > 1) / max(1, len(pairs))
    letters = "".join(" ".join(words[:20000]))
    letters = letters.replace(" ", "")
    freq = collections.Counter(letters)
    n = len(letters)
    base = sum((c / n) ** 2 for c in freq.values()) if n else 0
    serial = {}
    for d in range(1, 9):
        same = sum(1 for i in range(n - d) if letters[i] == letters[i + d])
        serial[d] = same / max(1, n - d) - base
    return {"wordlen_autocorr_whole": ac, "repeated_word_pairs": rep_pairs,
            **{f"letter_serial_d{d}": v for d, v in serial.items()}}


# ---- topic words ---------------------------------------------------------------------------------------

def topics(pages, shuffles=50, seed=SEED):
    import anchors
    parts = [[w for l in p for w in l] for p in pages]
    parts = [p for p in parts if p]
    n = sum(len(p) for p in parts)
    if len(parts) < 10 or n < 3000:
        return None
    sc = anchors.mz_scores(parts, shuffles=shuffles, seed=seed)
    strong = [w for w, (k, h, hs, i, low) in sc.items() if k >= 8 and low <= 0.02]
    info = sum(v[3] for v in sc.values())
    return {"words": n, "pages": len(parts), "topic_words_per_1000": 1000 * len(strong) / n,
            "information_bits_per_word": info}


# ---- words tied to pictures ----------------------------------------------------------------------------

def picture_features():
    feats = collections.defaultdict(set)
    with open(ROOT / "drawings" / "drawings.tsv", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t")]
    for r in rows:
        if r["kind"] and r["kind"] != "none":
            feats[r["page"]].add("drawn:" + r["kind"])
    with open(ROOT / "plants" / "plants.tsv", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t")]
    for r in rows:
        feats[r["page"]].add("plant")
        for k in ("leaf_margin", "arrangement"):
            if r.get(k):
                feats[r["page"]].add(f"{k}:{r[k]}")
    return feats


def jaccard(a, b):
    return len(a & b) / len(a | b) if a | b else 0.0


def picture_tie(page_words, sections, feats, shuffles=200, seed=SEED):
    """For each word on 3 to 30 pages, the mean likeness (Jaccard) of what is drawn on its pages; averaged over the words,
    against the same with each section's drawings shuffled among its pages. -> (real, null mean, share of nulls >= real)"""
    pages = [p for p in page_words if p in feats or p in sections]
    where = collections.defaultdict(set)
    for p in pages:
        for w in set(page_words[p]):
            where[w].add(p)
    words = [ps for ps in where.values() if 3 <= len(ps) <= 30]

    def score(f):
        tot = 0.0
        for ps in words:
            ps = sorted(ps)
            sims = [jaccard(f.get(a, set()), f.get(b, set())) for i, a in enumerate(ps) for b in ps[i + 1:]]
            tot += sum(sims) / len(sims)
        return tot / max(1, len(words))
    real = score(feats)
    rng = random.Random(seed)
    by_sec = collections.defaultdict(list)
    for p in pages:
        by_sec[sections.get(p, "")].append(p)
    nulls = []
    for _ in range(shuffles):
        f = {}
        for sec, ps in by_sec.items():
            got = [feats.get(p, set()) for p in ps]
            rng.shuffle(got)
            f.update(dict(zip(ps, got)))
        nulls.append(score(f))
    return real, statistics.mean(nulls), sum(1 for x in nulls if x >= real) / shuffles, len(words)


# ---- the runs ------------------------------------------------------------------------------------------

def write_tsv(path, rows, cols):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(f"# written by tools/meaning.py --run, seed {SEED}\n")
        f.write("\t".join(cols) + "\n")
        for r in rows:
            f.write("\t".join(f"{r[c]:.6g}" if isinstance(r.get(c), float) else str(r.get(c, "")) for c in cols) + "\n")


def run_all(log=print):
    T = texts()
    pub = published()
    rf = forest(pub)
    stats_in = {f"Ours - {i:03d}": as_lines(pages) for i, (name, (kind, pages)) in enumerate(T.items())}
    names = list(T)
    log(f"their measures on {len(stats_in)} texts")
    import hashlib
    key = hashlib.sha256(json.dumps(stats_in, sort_keys=True).encode()).hexdigest()
    cache = OUT / "measures-raw.json"
    old = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    if old.get("key") == key:
        got = old["rows"]
    else:
        got = run_stats(stats_in)
        OUT.mkdir(exist_ok=True)
        cache.write_text(json.dumps({"key": key, "seed": SEED, "rows": got}, allow_nan=True), encoding="utf-8")
    mrows = []
    for i, name in enumerate(names):
        vals = got[f"Ours - {i:03d}"]
        mrows.append({"text": name, "kind": T[name][0], "p_madeup": p_madeup(rf, vals), **vals})
    write_tsv(OUT / "measures.tsv", mrows, ["text", "kind", "p_madeup"] + MEASURES)
    log("long-range")
    lrows = []
    for name, (kind, pages) in T.items():
        lrows.append({"text": name, "kind": kind, **long_range(pages)})
    write_tsv(OUT / "long-range.tsv", lrows, ["text", "kind", "wordlen_autocorr_whole", "repeated_word_pairs"] + [f"letter_serial_d{d}" for d in range(1, 9)])
    log("topics")
    trows = []
    vp = voynich_pages()
    for name, (kind, pages) in T.items():
        t = topics(pages)
        if t:
            trows.append({"text": name, "kind": kind, **t})
    # within each Currier language, as anchors.py splits by hand
    for c in ("A", "B"):
        t = topics([ls for _, cc, _, ls in vp if cc == c])
        if t:
            trows.append({"text": f"Voynich, Currier {c} (within the hand)", "kind": "voynich", **t})
    write_tsv(OUT / "topics.tsv", trows, ["text", "kind", "words", "pages", "topic_words_per_1000", "information_bits_per_word"])
    log("pictures")
    feats = picture_features()
    sections = {p: s for p, _, s, _ in vp}
    prows = []
    for name in ("Voynich (development pages)", "Voynich, words shuffled within each page", "Voynich, words shuffled across the text"):
        pages = T[name][1]
        pw = {p: [w for l in ls for w in l] for (p, *_), ls in zip(vp, pages)}
        real, null, share, n = picture_tie(pw, sections, feats)
        prows.append({"text": name, "kind": T[name][0], "words": n, "likeness": real, "shuffled_pictures": null, "p": share})
    write_tsv(OUT / "pictures.tsv", prows, ["text", "kind", "words", "likeness", "shuffled_pictures", "p"])
    return mrows, lrows, trows, prows


def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t"))


def write_reproduce():
    rows, voy_pub, voy_ours, _ = reproduce()
    OUT.mkdir(exist_ok=True)
    write_tsv(OUT / "reproduce.tsv", rows + [{"measure": f"forest p(made up): {n}", "texts": "", "rank_correlation": f"{voy_pub[n]:.3f} published, {voy_ours.get(n, float('nan')):.3f} rerun"} for n in voy_pub],
              ["measure", "texts", "rank_correlation"])
    return rows, voy_pub, voy_ours


# ---- web and checks ------------------------------------------------------------------------------------

WEB = ROOT / "web" / "site" / "data" / "meaning.json"


CODE_TWICE = "cipher-naibbe-pliny"  # the Naibbe cipher again (C1), read in as if it were a language


def web_data():
    m, l, t, p = ([r for r in read_tsv(OUT / f) if r["text"] != CODE_TWICE]
                  for f in ("measures.tsv", "long-range.tsv", "topics.tsv", "pictures.tsv"))
    num = lambda v: round(float(v), 4)
    keep = ["p_madeup", "compression", "repeated_words", "repeated_chars", "wordbias_mean", "charbias_mean", "wordlen_autocorr", "zipf"]
    return {"answer": read_answer(),
            "measures": [{"text": r["text"], "kind": r["kind"], **{k: num(r[k]) for k in keep}} for r in m],
            "long": [{"text": r["text"], "kind": r["kind"], "wordlen_autocorr": num(r["wordlen_autocorr_whole"]),
                      "repeated_pairs": num(r["repeated_word_pairs"]), "serial": num(r["letter_serial_d2"])} for r in l],
            "topics": [{"text": r["text"], "kind": r["kind"], "per_1000": num(r["topic_words_per_1000"]),
                        "bits": num(r["information_bits_per_word"])} for r in t
                       if "(within the hand)" not in r["text"]],  # the same two rows as Currier A and B
            "copies": [{"text": r["text"], "kind": r["kind"], "near_copies": num(r["near_copies"]), "shuffled": num(r["shuffled"])} for r in read_tsv(OUT / "filler.tsv")
                       if r["text"] != CODE_TWICE],
            "pictures": [{"text": r["text"], "kind": r["kind"], "words": int(r["words"]), "likeness": num(r["likeness"]), "null": num(r["shuffled_pictures"]),
                          "p": num(r["p"])} for r in p],
            "tests": ["measures", "long", "topics", "pictures"]}


def read_answer():
    f = OUT / "meaning.md"
    if not f.exists():
        return ""
    for line in f.read_text(encoding="utf-8").splitlines():
        if line.startswith("**Answer:"):
            return line.strip("*").replace("Answer:", "").strip(" *")
    return ""


def check():
    faults = []
    for f in ("measures.tsv", "long-range.tsv", "topics.tsv", "pictures.tsv", "reproduce.tsv"):
        p = OUT / f
        if not p.exists():
            faults.append(f"meaning/{f} missing")
            continue
        head = p.read_text(encoding="utf-8").splitlines()[0]
        if f"seed {SEED}" not in head:
            faults.append(f"meaning/{f} names no seed")
        rows = read_tsv(p)
        if not rows:
            faults.append(f"meaning/{f} has no rows")
        if f != "reproduce.tsv" and any(not r.get("text") or r.get("kind") not in KINDS for r in rows):
            faults.append(f"meaning/{f}: a row with no text or an unknown kind")
    if not faults:
        kinds = {r["kind"] for r in read_tsv(OUT / "measures.tsv")}
        if kinds != set(KINDS):
            faults.append(f"measures.tsv covers {sorted(kinds)}, not all five kinds")
        md = OUT / "meaning.md"
        if not md.exists() or not read_answer():
            faults.append("meaning/meaning.md has no **Answer:** line")
        if WEB.exists() and json.loads(WEB.read_text(encoding="utf-8")) != web_data():
            faults.append("web/site/data/meaning.json is out of date: run --web")
        if WEB.exists():
            d = json.loads(WEB.read_text(encoding="utf-8"))
            for t in d["tests"]:
                if not d.get(t):
                    faults.append(f"meaning.json has no chart for {t}")
    return faults


def self_test():
    fails = 0

    def expect(name, ok):
        nonlocal fails
        if not ok:
            fails += 1
            print("FAIL", name)

    expect("Moran's I on a chain: alternating values are negative", moran_chain([1, 5, 1, 5, 1, 5]) < -0.9)
    expect("Moran's I on a chain: runs are positive", moran_chain([1, 1, 1, 5, 5, 5]) > 0.5)
    expect("cut_like cuts pages of the given sizes", [sum(len(l) for l in p) for p in cut_like(list("abcdefghij"), [4, 6])] == [4, 6])
    lr = long_range([[["ab", "ab", "cd", "ab", "ab", "cd"] * 50]])
    expect("long range: a text that repeats its pairs has many repeated pairs", lr["repeated_word_pairs"] > 0.9)
    # planted topic words: a made-up text whose pages each use one word of their own, found as topic words;
    # none in a copy whose words are shuffled across the pages
    rng = random.Random(1)
    common = [f"w{i}" for i in range(60)]
    pages = []
    for k in range(30):
        ws = [rng.choice(common) for _ in range(140)] + [f"topic{k % 6}"] * 12
        rng.shuffle(ws)
        pages.append([ws[i:i + 8] for i in range(0, len(ws), 8)])
    t = topics(pages, shuffles=30)
    flat = [w for p in pages for l in p for w in l]
    rng.shuffle(flat)
    it = iter(flat)
    shuffled = [[[next(it) for _ in l] for l in p] for p in pages]
    t2 = topics(shuffled, shuffles=30)
    expect("planted topic words are found", t and t["topic_words_per_1000"] * t["words"] / 1000 >= 5)
    expect("few are found when the words are shuffled across pages, and far less information",
           t2 and t2["topic_words_per_1000"] * t2["words"] / 1000 <= 3 and t["information_bits_per_word"] > 2 * t2["information_bits_per_word"])
    feats = {"p1": {"a"}, "p2": {"a"}, "p3": {"a"}, "p4": {"b"}, "p5": {"b"}, "p6": {"b"}}
    pw = {"p1": ["x"], "p2": ["x"], "p3": ["x"], "p4": ["y"], "p5": ["y"], "p6": ["y"]}
    real, null, share, n = picture_tie(pw, {p: "S" for p in pw}, feats, shuffles=200)
    expect("words tied to pictures beat shuffled pictures", real == 1.0 and null < 0.8 and share < 0.2)
    if (OUT / "meaning.md").exists() and WEB.exists():
        d = json.loads(WEB.read_text(encoding="utf-8"))
        expect("every test in meaning.md has its chart in meaning.json", all(d.get(k) for k in d["tests"]))
    print(f"self-test: {fails} failures")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser()
    for a in ("fetch", "reproduce", "run", "web", "check", "self-test"):
        ap.add_argument("--" + a, action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.fetch:
        print("repo.zip", fetch())
    if a.reproduce:
        rows, vp, vo = write_reproduce()
        for r in rows:
            print(r["measure"], r["rank_correlation"])
        for n in vp:
            print(f"{n}: forest p(made up) {vp[n]:.3f} on their numbers, {vo.get(n, float('nan')):.3f} on ours")
    if a.run:
        run_all()
    if a.web:
        WEB.write_text(json.dumps(web_data(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("wrote", WEB)
    if a.check:
        faults = check()
        for f in faults:
            print(f)
        print(f"check: {len(faults)} faults")
        return 1 if faults else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
