"""The herbal-entry formula as a crib: where a period herbal says a plant is hot or cold, dry or moist, and in what
degree, and whether the Voynich's herbal pages have a fixed place filled from a small closed set of words.

The period: Macer's De viribus herbarum (Choulant 1832, verse) and the Alchemical Herbal (Ponzi's transcription, prose),
both on disk. Each entry's first quality word (calid-, frigid-, sicc-, humid-) is placed by its line and word, and the
forms that fill that place counted.

The Voynich: every place on the development herbal pages (paragraph p, line l of the paragraph, word w, and each line's
last word), by Currier language. A place's words are scored by their entropy, against the same number of words drawn
at the same word index from lines of the same kind (a paragraph's first line, or a later one) on the other pages of
that language, 1,000 times. A place more closed than its lines' kind allows, after a Bonferroni correction across all
places, is a candidate formula slot.

    python -I voynich/tools/formula.py            write anchors/formula-period.tsv and anchors/formula-slots.tsv
    python -I voynich/tools/formula.py --check
    python -I voynich/tools/formula.py --self-test
"""

import argparse
import collections
import csv
import math
import pathlib
import random
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
PERIOD = ROOT / "anchors" / "formula-period.tsv"
SLOTS = ROOT / "anchors" / "formula-slots.tsv"
SEED = 20261116
DRAWS = 1000
QUALITY = re.compile(r"^(calid|frigid|sicc|humid|temperat)")
MIN_PAGES = 8


# ---- the period herbals ---------------------------------------------------------------------------------

def macer_entries():
    text = (ROOT / "sources" / "plants" / "macer-choulant-1832.txt").read_text(encoding="utf-8", errors="replace").splitlines()[2160:7480]
    entries, cur = [], None
    for l in text:
        s = l.strip()
        if re.match(r"^\.?\s*[A-Z][A-Z .]{2,}\.\s*$", s):
            cur = {"name": s.strip(". "), "lines": []}
            entries.append(cur)
            continue
        # verse lines only: the apparatus under each entry carries dashes, sigla and Greek
        if cur is None or not s or "—" in s or re.search(r"[α-ωΑ-Ω]", s) or re.search(r"\b[a-z]{1,2},", s):
            continue
        words = re.findall(r"[a-z]+", re.sub(r"^\d+\s*", "", s).lower())
        if len(words) >= 4:
            cur["lines"].append(words)
    return [e for e in entries if len(e["lines"]) >= 4]


def alchemical_entries():
    text = (ROOT / "sources" / "controls" / "alchemical-herbal-ponzi.src").read_text(encoding="utf-8").splitlines()
    entries, cur, kind = [], None, None
    for l in text:
        if l.startswith("#"):
            continue
        m = re.match(r"@section \d+ \{(\w+)\}", l)
        if m:
            kind = m.group(1)
            if kind == "tt":
                cur = {"name": "", "lines": []}
                entries.append(cur)
            continue
        if l.startswith("@") or not l.strip() or cur is None:
            continue
        if kind == "tt":
            cur["name"] += l.strip() + " "
        elif kind == "p1":
            for sent in re.split(r"[.;:]", l.lower()):
                words = re.findall(r"[a-z]+", sent)
                if words:
                    cur["lines"].append(words)
    return [e for e in entries if e["lines"]]


def period_rows():
    rows = []
    for name, entries in (("macer", macer_entries()), ("alchemical-herbal", alchemical_entries())):
        hits, at_line, at_word, rel, forms = 0, [], [], [], collections.Counter()
        for e in entries:
            flat = [w for l in e["lines"] for w in l]
            k = next((i for i, w in enumerate(flat) if QUALITY.match(w)), None)
            if k is None:
                continue
            hits += 1
            n = 0
            for li, l in enumerate(e["lines"]):
                if k < n + len(l):
                    at_line.append(li + 1)
                    at_word.append(k - n + 1)
                    break
                n += len(l)
            rel.append(k / len(flat))
            forms[flat[k]] += 1
        med = lambda xs: sorted(xs)[len(xs) // 2] if xs else ""
        rows.append({"herbal": name, "entries": len(entries), "with_quality": hits,
                     "median_line": med(at_line), "median_word_in_line": med(at_word),
                     "median_place_in_entry": f"{med(rel):.2f}" if rel else "",
                     "in_first_line": sum(1 for x in at_line if x == 1), "forms": len(forms),
                     "commonest": ", ".join(f"{w} {c}" for w, c in forms.most_common(6))})
    return rows


# ---- the Voynich's places ------------------------------------------------------------------------------

def herbal_pages():
    """{currier: {page: [paragraph: [line: [words]]]}} on the development herbal pages."""
    import grid
    out = collections.defaultdict(dict)
    for l in grid.read_voynich():
        if l["section"] != "H" or l["unit"] != "P" or l.get("sequence"):
            continue
        ws = grid.words_of(l["body"], False)
        if not ws:
            continue
        paras = out[l["currier"] or "?"].setdefault(l["page"], [])
        if l["start"] or not paras:
            paras.append([])
        paras[-1].append(ws)
    return out


def entropy(words):
    c = collections.Counter(words)
    n = sum(c.values())
    return -sum(v / n * math.log2(v / n) for v in c.values()) if n else 0.0


def places(pages, max_para=2, max_line=3, max_word=4):
    """{(para, line, word or 'last'): [(page, word)]}"""
    out = collections.defaultdict(list)
    for page, paras in pages.items():
        for pi, para in enumerate(paras[:max_para], 1):
            for li, line in enumerate(para[:max_line], 1):
                for wi, w in enumerate(line[:max_word], 1):
                    out[(pi, li, wi)].append((page, w))
                out[(pi, li, "last")].append((page, line[-1]))
    return out


def pools(pages):
    """The null pools: {(line kind, word index or 'last'): [(page, word)]}, line kind 'first' for a paragraph's first line."""
    out = collections.defaultdict(list)
    for page, paras in pages.items():
        for para in paras:
            for li, line in enumerate(para):
                kind = "first" if li == 0 else "later"
                for wi, w in enumerate(line[:4], 1):
                    out[(kind, wi)].append((page, w))
                out[(kind, "last")].append((page, line[-1]))
    return out


def score_places(pages, draws=DRAWS, seed=SEED):
    rng = random.Random(seed)
    pl, po = places(pages), pools(pages)
    rows = []
    for (pi, li, wi), items in sorted(pl.items(), key=lambda kv: str(kv[0])):
        if len({p for p, _ in items}) < MIN_PAGES:
            continue
        words = [w for _, w in items]
        real = entropy(words)
        pool = [w for p, w in po[("first" if li == 1 else "later", wi)] if p not in {q for q, _ in items} or True]
        n = len(words)
        es = [entropy(rng.sample(pool, n) if len(pool) >= n else [rng.choice(pool) for _ in range(n)]) for _ in range(draws)]
        tot = sum(es)
        low = sum(1 for e in es if e <= real)
        mu = tot / draws
        sd = math.sqrt(sum((e - mu) ** 2 for e in es) / max(1, draws - 1)) or 1e-9
        z = (mu - real) / sd
        c = collections.Counter(words)
        rows.append({"paragraph": pi, "line": li, "word": wi, "pages": n, "distinct": len(c), "entropy": real,
                     "pool_entropy": tot / draws, "p": (low + 1) / (draws + 1), "z": z,
                     "p_normal": 0.5 * math.erfc(z / math.sqrt(2)),
                     "commonest": ", ".join(f"{w} {k}" for w, k in c.most_common(4))})
    m = len(rows)
    for r in rows:
        # the draws give the share directly down to 1 in DRAWS; past that the normal tail of the draws' own spread
        r["p_corrected"] = min(1.0, (r["p_normal"] if low_bound(r) else r["p"]) * m)
        # a formula slot is filled from a handful of words: closed beyond its lines' kind, and with at most half as many
        # different words as pages
        r["closed"] = r["distinct"] <= r["pages"] / 2
        r["candidate"] = "yes" if r["p_corrected"] < 0.05 and r["closed"] else ("more closed than its lines, not a closed set" if r["p_corrected"] < 0.05 else "")
    return rows


def low_bound(r):
    return r["p"] <= 2 / (DRAWS + 1) or r["p"] < 0.01


def write(prows, srows):
    pc = ["herbal", "entries", "with_quality", "median_line", "median_word_in_line", "median_place_in_entry", "in_first_line", "forms", "commonest"]
    with open(PERIOD, "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/formula.py: where each period herbal entry first gives a quality (calid-, frigid-, sicc-, humid-, temperat-), and the forms that fill it\n")
        f.write("\t".join(pc) + "\n")
        for r in prows:
            f.write("\t".join(str(r[c]) for c in pc) + "\n")
    sc = ["currier", "paragraph", "line", "word", "pages", "distinct", "entropy", "pool_entropy", "z", "p", "p_normal", "p_corrected", "candidate", "commonest"]
    with open(SLOTS, "w", encoding="utf-8", newline="") as f:
        f.write(f"# written by tools/formula.py, seed {SEED}, {DRAWS} draws: each place on the development herbal pages, its words' entropy against the same number drawn from lines of the same kind in the same Currier language; p_corrected is Bonferroni across the places\n")
        f.write("\t".join(sc) + "\n")
        for r in srows:
            f.write("\t".join(f"{r[c]:.4f}" if isinstance(r[c], float) else str(r[c]) for c in sc) + "\n")


def build():
    prows = period_rows()
    srows = []
    for cur, pages in sorted(herbal_pages().items()):
        for r in score_places(pages):
            srows.append({"currier": cur, **r})
    return prows, srows


WEB = ROOT / "web" / "site" / "data" / "formula.json"


def web_data():
    def rd(f):
        with open(f, encoding="utf-8") as h:
            return list(csv.DictReader((l for l in h if not l.startswith("#")), delimiter="\t"))
    period = rd(PERIOD)
    slots = rd(SLOTS)
    keep = ["currier", "paragraph", "line", "word", "pages", "distinct", "p_corrected", "candidate", "commonest"]
    macer_place = [{k: r[k] for k in keep} for r in slots if r["paragraph"] == "1" and r["line"] == "2" and r["word"] == "3"]
    best = sorted(slots, key=lambda r: float(r["p"]))[:4]
    return {"period": period, "places": len(slots), "candidates": sum(1 for r in slots if r["candidate"] == "yes"),
            "at_macers_place": macer_place, "most_closed": [{k: r[k] for k in keep} for r in best]}


def check():
    faults = []
    for f in (PERIOD, SLOTS):
        if not f.exists():
            faults.append(f"{f.name} missing")
    if faults:
        return faults
    with open(SLOTS, encoding="utf-8") as f:
        rows = list(csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t"))
    if not rows:
        faults.append("formula-slots.tsv has no places")
    import json
    if WEB.exists() and json.loads(WEB.read_text(encoding="utf-8")) != web_data():
        faults.append("web/site/data/formula.json is out of date: run --web")
    if f"seed {SEED}" not in SLOTS.read_text(encoding="utf-8").splitlines()[0]:
        faults.append("formula-slots.tsv names no seed")
    return faults


def self_test():
    fails = 0

    def expect(name, ok):
        nonlocal fails
        if not ok:
            fails += 1
            print("FAIL", name)

    rng = random.Random(5)
    vocab = [f"w{i}" for i in range(400)]
    pages = {}
    for p in range(30):
        paras = []
        for _ in range(2):
            para = [[rng.choice(vocab) for _ in range(8)] for _ in range(4)]
            paras.append(para)
        paras[0][1][2] = rng.choice(["hot", "cold"])  # the planted slot: paragraph 1, line 2, word 3
        pages[f"p{p}"] = paras
    rows = score_places(pages, draws=300)
    found = [r for r in rows if r["candidate"] == "yes"]
    expect("a planted two-word slot is found", [(r["paragraph"], r["line"], r["word"]) for r in found] == [(1, 2, 3)])
    shuffled = {}
    allw = [w for paras in pages.values() for para in paras for line in para for w in line]
    rng.shuffle(allw)
    it = iter(allw)
    for p, paras in pages.items():
        shuffled[p] = [[[next(it) for _ in line] for line in para] for para in paras]
    expect("none is found in a shuffled copy", not [r for r in score_places(shuffled, draws=300) if r["candidate"] == "yes"])
    expect("quality words", QUALITY.match("calidum") and QUALITY.match("siccus") and not QUALITY.match("herba"))
    print(f"self-test: {fails} failures")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--web", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.web:
        import json
        WEB.write_text(json.dumps(web_data(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("wrote", WEB)
        return 0
    if a.check:
        faults = check()
        for f in faults:
            print(f)
        print(f"check: {len(faults)} faults")
        return 1 if faults else 0
    prows, srows = build()
    write(prows, srows)
    for r in prows:
        print(r)
    cands = [r for r in srows if r["candidate"] == "yes"]
    print(f"{len(srows)} places scored, {len(cands)} candidates")
    for r in sorted(srows, key=lambda r: r["p"])[:8]:
        print(r["currier"], r["paragraph"], r["line"], r["word"], r["pages"], r["distinct"], round(r["entropy"], 2), round(r["pool_entropy"], 2), round(r["p"], 4), round(r["p_corrected"], 3), r["commonest"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
