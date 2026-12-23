"""How each Voynich sign behaves, and which signs behave alike: the sign grid, after Kober and Ventris.

    python -I voynich/tools/grid.py --check        # hold the reading, and every grid/ table written so far, to its sources
    python -I voynich/tools/grid.py --counts       # write grid/positions.tsv and grid/neighbors.tsv
    python -I voynich/tools/grid.py --behaviors    # write grid/behaviors.tsv, every defined measure, on the Voynich and the controls
    python -I voynich/tools/grid.py --grid         # write grid/families.tsv, grid/grid.tsv and grid/grid-moves.tsv
    python -I voynich/tools/grid.py --stacked      # write grid/stacked.tsv, every measure with the stacked glyphs read both ways
    python -I voynich/tools/grid.py --groupings    # write grid/groupings.tsv, the named groupings measured with the comma both ways
    python -I voynich/tools/grid.py --sheets       # write grid/sheets.tsv and grid/sheet-orders.tsv
    python -I voynich/tools/grid.py --spaces       # write grid/spaces.tsv, each comma read as a space or not
    python -I voynich/tools/grid.py --theories     # write grid/theory-tests.tsv, each reading of glyphs/theories.md weighed
    python -I voynich/tools/grid.py --web          # write web/site/data/grid.json for ryanallen.com/voynich/grid.html
    python -I voynich/tools/grid.py --self-test

Reads the ZL 3b text in text/, one file a page, and keeps only the pages
holdout.tsv sets as development: a final page gives no count here. Each line
keeps its locus, its unit (P paragraph, L label, C circular, R radial), whether
it opens or closes a paragraph, and its page's hand, Currier language, section
and sheet. Each word is read two ways: in EVA, one sign a letter, and in
Currier's units, where ch, sh, the bench gallows cth, ckh, cph and cfh, and
in, iin and iiin are one sign each (METHODS.md, "The text the rungs run on").
A dot is a space; a comma is an uncertain space, kept in the word so each
count can be made with it read either way.

The control texts in sources/controls/ (and Macer in sources/plants/) are read
into the same shape: lines of words, a heading as a label, with no hand,
section or sheet.
"""

import argparse
import csv
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEXT = ROOT / "text"
HOLDOUT = ROOT / "pages" / "holdout.tsv"
CONTROLS = ROOT / "sources" / "controls"
MACER = ROOT / "sources" / "plants" / "macer-choulant-1832.txt"
GRID = ROOT / "grid"
CURRIER = ["iiin", "iin", "in", "cth", "ckh", "cph", "cfh", "ch", "sh"]
UNCERTAIN = ","


def read_tsv(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t"))


def clean(body):
    """A ZL line's text with its markup out: an alternative reading [a:o] is its first, braces round joined
    letters go and keep the letters, a rare character @nnn; stays as one sign written @nnn, a plant
    intrusion <-> is a space, every other <...> goes."""
    body = re.sub(r"\[([^:\]]*):[^\]]*\]", r"\1", body)
    body = body.replace("<->", ".")
    body = re.sub(r"<[^>]*>", "", body)
    body = re.sub(r"@(\d+);", r"@\1", body)
    return re.sub(r"[{}!*$%\[\]]", "", body)


def eva_signs(word):
    """EVA: one sign a letter, a rare character @nnn one sign."""
    return re.findall(r"@\d+|.", word)


def currier_signs(word):
    """Currier's units: the longest of CURRIER first, else one letter."""
    out, i = [], 0
    while i < len(word):
        if word[i] == "@":
            m = re.match(r"@\d+", word[i:])
            out.append(m.group(0))
            i += len(m.group(0))
            continue
        for u in CURRIER:
            if word.startswith(u, i):
                out.append(u)
                i += len(u)
                break
        else:
            out.append(word[i])
            i += 1
    return out


def words_of(body, comma_space=True):
    """The words of a cleaned line: split on dots and, when comma_space, on commas; otherwise a comma stays
    inside its word and is taken out of the letters."""
    parts = re.split(r"[.\s]+" if not comma_space else r"[.,\s]+", body)
    return [p.replace(UNCERTAIN, "") for p in parts if p.replace(UNCERTAIN, "")]


def read_page(page, text, meta):
    """The lines of one page: dicts of page, locus, unit, start (opens a paragraph), end (closes one),
    the cleaned body, and the page's hand, currier, section and sheet."""
    out = []
    for l in text.splitlines():
        m = re.match(r"<([^.>]+\.[^,>]+),([@+=*&~/])([A-Z])[^>]*>\s*(.*)", l)
        if not m:
            continue
        raw = m.group(4)
        body = clean(raw)
        ws = words_of(body, comma_space=False)
        out.append({"page": page, "locus": m.group(1), "unit": m.group(3), "start": "<%>" in raw,
                    "end": "<$>" in raw, "body": body, "sequence": bool(ws) and all(len(eva_signs(w)) == 1 for w in ws),
                    "hand": meta.get("hand", ""),
                    "currier": meta.get("currier", ""), "section": meta.get("section", ""), "sheet": meta.get("sheet", "")})
    return out


def read_voynich(final=False):
    """Every line of the development pages (or, with final, of the final pages too), in book order of text/."""
    meta = {r["page"]: r for r in read_tsv(HOLDOUT)}
    lines = []
    for f in sorted(TEXT.glob("*.txt")):
        page = f.stem
        m = meta.get(page)
        if not m or (m["set"] != "development" and not final):
            continue
        lines += read_page(page, f.read_text(encoding="utf-8"), m)
    return lines


def control_line(text, locus, unit="P", start=False):
    body = re.sub(r"[^a-z\s]", " ", text.lower().replace("j", "i").replace("v", "u"))
    return {"page": "", "locus": locus, "unit": unit, "start": start, "end": False, "body": ".".join(body.split()),
            "hand": "", "currier": "", "section": "", "sheet": ""}


def read_alchemical(text):
    """Ponzi's Alchemical Herbal from Stolfi's format: a {tt} heading is a label, a {p1} paragraph a P line."""
    out, kind, n = [], None, 0
    for l in text.splitlines():
        if l.startswith("#"):
            continue
        m = re.match(r"@section \d+ \{(\w+)\}", l)
        if m:
            kind = m.group(1)
            continue
        if l.startswith("@") or not l.strip() or kind not in ("tt", "p1"):
            continue
        n += 1
        out.append(control_line(re.sub(r"\{[^}]*\}", "", l), f"ahl.{n}", "L" if kind == "tt" else "P", kind == "p1"))
    return out


def read_macer(text, start=2160, end=7480):
    """Macer's verse lines 2160 to 7480 of Choulant's edition, as plants.py reads them, each a line."""
    out = []
    for i, l in enumerate(text.splitlines()[start:end], start):
        if re.search(r"[A-Za-z]{3}", l):
            out.append(control_line(l, f"macer.{i}"))
    return out


def read_ricette(text):
    """The LVII Ricette from "I." on: a roman numeral line is a heading, a lone capital is joined to the
    line after it (the edition's drop capitals)."""
    lines = text.splitlines()
    i0 = next(i for i, l in enumerate(lines) if l.strip() == "I.")
    out, carry, n = [], "", 0
    for l in lines[i0:]:
        s = l.strip()
        if re.fullmatch(r"[IVXLC]+\.", s):
            n += 1
            continue
        if re.fullmatch(r"[A-Z]", s):
            carry = s
            continue
        if carry:
            s, carry = carry + s, ""
        out.append(control_line(s, f"ricette.{n}", "P", True))
    return out


def read_naibbe(text, name="naibbe"):
    """Greshko's ciphertext: its own lines kept, a blank line opening a paragraph."""
    out, blank = [], True
    for i, l in enumerate(text.splitlines()):
        if not l.strip():
            blank = True
            continue
        out.append({"page": "", "locus": f"{name}.{i}", "unit": "P", "start": blank, "end": False,
                    "body": ".".join(l.split()), "hand": "", "currier": "", "section": "", "sheet": ""})
        blank = False
    return out


def read_controls():
    def txt(p):
        return p.read_text(encoding="utf-8", errors="replace")
    return {"alchemical-herbal": read_alchemical(txt(CONTROLS / "alchemical-herbal-ponzi.src")),
            "macer": read_macer(txt(MACER)),
            "ricette": read_ricette(txt(CONTROLS / "ricette-raw.txt")),
            "naibbe-pliny": read_naibbe(txt(CONTROLS / "naibbe" / "nathist_output_ciphertext.txt"))}


def count_words(lines, comma_space=True):
    return sum(len(words_of(l["body"], comma_space)) for l in lines)


ALPHABETS = {"eva": eva_signs, "currier": currier_signs}
SPLITS = ["hand", "currier", "section", "sheet"]
POSITIONS = GRID / "positions.tsv"
NEIGHBORS = GRID / "neighbors.tsv"
EDGE = "#"


def word_signs(lines, alphabet, comma_space):
    """Each word of the lines as its signs, leaving out sequences and words with an unreadable sign."""
    split = ALPHABETS[alphabet]
    for l in lines:
        if l.get("sequence"):
            continue
        for w in words_of(l["body"], comma_space):
            if "?" not in w:
                yield l, split(w)


def strata(lines, splits=SPLITS):
    """(kind, value, lines): pooled, then each split's values in turn."""
    yield "pooled", "all", lines
    for s in splits:
        for v in sorted({l[s] for l in lines if l[s]}):
            yield s, v, [l for l in lines if l[s] == v]


def positions(lines, alphabet, comma_space):
    """sign -> [occurrences, initial, medial, final, alone, sum of relative place, eligible-2, eligible-3]."""
    out = {}
    for _, signs in word_signs(lines, alphabet, comma_space):
        n = len(signs)
        for i, s in enumerate(signs):
            r = out.setdefault(s, [0, 0, 0, 0, 0, 0.0, 0, 0])
            r[0] += 1
            if n == 1:
                r[4] += 1
                continue
            r[6] += 1
            r[1] += i == 0
            r[3] += i == n - 1
            r[5] += i / (n - 1)
            if n >= 3:
                r[7] += 1
                r[2] += 0 < i < n - 1
    return out


def neighbors(lines, alphabet, comma_space):
    """(sign, next) -> count, inside words, with EDGE before the first sign and after the last."""
    out = {}
    for _, signs in word_signs(lines, alphabet, comma_space):
        seq = [EDGE] + signs + [EDGE]
        for a, b in zip(seq, seq[1:]):
            out[(a, b)] = out.get((a, b), 0) + 1
    return out


def write_counts():
    lines = read_voynich()
    pos_rows, nb_rows = [], []
    for alphabet in ALPHABETS:
        for spaces, cs in (("sure", False), ("comma", True)):
            for kind, value, ls in strata(lines):
                for s, r in sorted(positions(ls, alphabet, cs).items(), key=lambda kv: -kv[1][0]):
                    n, ini, med, fin, alone, rel, e2, e3 = r
                    pos_rows.append([alphabet, spaces, kind, value, s, n, ini, med, fin, alone, e2, e3,
                                     f"{ini / e2:.4f}" if e2 else "", f"{med / e3:.4f}" if e3 else "",
                                     f"{fin / e2:.4f}" if e2 else "", f"{alone / n:.4f}", f"{rel / e2:.4f}" if e2 else "",
                                     "small" if n < 30 else ""])
            for kind, value, ls in strata(lines, ["hand", "currier", "section"]):
                nb = neighbors(ls, alphabet, cs)
                tot = {}
                for (a, b), c in nb.items():
                    tot[a] = tot.get(a, 0) + c
                for (a, b), c in sorted(nb.items(), key=lambda kv: (kv[0][0], -kv[1])):
                    nb_rows.append([alphabet, spaces, kind, value, a, b, c, tot[a], f"{c / tot[a]:.4f}"])
    GRID.mkdir(exist_ok=True)
    head = "# written by tools/grid.py --counts from the development pages of holdout.tsv; sequences and words with ? left out\n"
    with open(POSITIONS, "w", encoding="utf-8", newline="") as f:
        f.write(head)
        f.write("\t".join(["alphabet", "spaces", "split", "stratum", "sign", "n", "initial", "medial", "final", "alone",
                           "in_words_2plus", "in_words_3plus", "initial_share", "medial_share", "final_share", "alone_share",
                           "mean_place", "note"]) + "\n")
        for r in pos_rows:
            f.write("\t".join(map(str, r)) + "\n")
    with open(NEIGHBORS, "w", encoding="utf-8", newline="") as f:
        f.write(head.replace("left out", f"left out; {EDGE} is a word's edge; split by hand, currier and section, not by sheet"))
        f.write("\t".join(["alphabet", "spaces", "split", "stratum", "sign", "next", "count", "of_sign", "share"]) + "\n")
        for r in nb_rows:
            f.write("\t".join(map(str, r)) + "\n")
    print(f"positions.tsv: {len(pos_rows)} rows; neighbors.tsv: {len(nb_rows)} rows")
    return 0


GALLOWS = {"k", "t", "p", "f", "cth", "ckh", "cph", "cfh"}
SHUFFLES = 200
CORPUS = "ZL 3b, development pages of holdout.tsv (seed 20261115, draw 719)"


def wilson(k, n, z=1.96):
    import math
    if not n:
        return "", ""
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return f"{max(0, c - h):.4f}", f"{min(1, c + h):.4f}"


def entropy(counts):
    import math
    n = sum(counts.values())
    return -sum(c / n * math.log2(c / n) for c in counts.values() if c) if n else 0.0


def js_distance(a, b):
    """Jensen–Shannon distance (base 2, 0 to 1) between two count dicts."""
    import math
    na, nb = sum(a.values()), sum(b.values())
    if not na or not nb:
        return 0.0
    keys = set(a) | set(b)
    m = {k: (a.get(k, 0) / na + b.get(k, 0) / nb) / 2 for k in keys}
    def kl(x, nx):
        return sum(x.get(k, 0) / nx * math.log2(x.get(k, 0) / nx / m[k]) for k in keys if x.get(k, 0))
    return math.sqrt(max(0.0, (kl(a, na) + kl(b, nb)) / 2))


def edits(a, b, cap=3):
    """The sign edit distance between two sign lists, or cap when it is cap or more."""
    if abs(len(a) - len(b)) >= cap:
        return cap
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, y in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y))
        if min(cur) >= cap:
            return cap
        prev = cur
    return min(prev[-1], cap)


def line_words(lines, alphabet, comma_space):
    """Each line (not a sequence) as its list of words, each word its signs; a ? word kept, for repeats."""
    split = ALPHABETS[alphabet]
    return [(l, [split(w) for w in words_of(l["body"], comma_space)]) for l in lines if not l.get("sequence")]


def shuffled(lw, rng):
    """The same lines with their words moved at random within each hand and section block, line lengths kept."""
    blocks = {}
    for l, ws in lw:
        blocks.setdefault((l.get("hand"), l.get("section")), []).extend(ws)
    for b in blocks.values():
        rng.shuffle(b)
    out = []
    for l, ws in lw:
        b = blocks[(l.get("hand"), l.get("section"))]
        out.append((l, [b.pop() for _ in ws]))
    return out


def order_measures(lw):
    """The measures a shuffle can change: name -> (numerator, denominator, value)."""
    pairs = same = runs = e1 = e2 = nlines = 0
    first, rest_first, last, rest_last = {}, {}, {}, {}
    pf_g = pf_n = ot_g = ot_n = 0
    lab, txt = {}, {}
    for l, ws in lw:
        ws = [w for w in ws if w]
        if not ws:
            continue
        nlines += 1
        k = 1
        for a, b in zip(ws, ws[1:]):
            pairs += 1
            if a == b:
                same += 1
                k += 1
            else:
                if k >= 3:
                    runs += 1
                k = 1
                d = edits(a, b)
                e1 += d == 1
                e2 += d == 2
        runs += k >= 3
        if l["unit"] == "P":
            for i, w in enumerate(ws):
                (first if i == 0 else rest_first)[w[0]] = (first if i == 0 else rest_first).get(w[0], 0) + 1
                (last if i == len(ws) - 1 else rest_last)[w[-1]] = (last if i == len(ws) - 1 else rest_last).get(w[-1], 0) + 1
                g = w[0] in GALLOWS
                if l["start"]:
                    pf_g += g
                    pf_n += 1
                else:
                    ot_g += g
                    ot_n += 1
                txt[w[0]] = txt.get(w[0], 0) + 1
        elif l["unit"] == "L":
            for w in ws:
                lab[w[0]] = lab.get(w[0], 0) + 1
    ratio = (pf_g / pf_n) / (ot_g / ot_n) if pf_n and ot_n and ot_g else 0.0
    return {"REP.adjacent": (same, pairs, same / pairs if pairs else 0.0),
            "REP.run3": (runs, nlines, runs / nlines if nlines else 0.0),
            "NEAR.edit1": (e1, pairs, e1 / pairs if pairs else 0.0),
            "NEAR.edit2": (e2, pairs, e2 / pairs if pairs else 0.0),
            "LINE.first": (sum(first.values()), sum(rest_first.values()), js_distance(first, rest_first)),
            "LINE.last": (sum(last.values()), sum(rest_last.values()), js_distance(last, rest_last)),
            "PARA.gallows": (pf_g, pf_n, ratio),
            "LAB.first": (sum(lab.values()), sum(txt.values()), js_distance(lab, txt))}


def text_measures(lines, alphabet, comma_space):
    """The measures of the signs and words themselves: rows of (measure, item, numerator, denominator, value)."""
    rows = []
    words = [s for _, s in word_signs(lines, alphabet, comma_space)]
    signs, nb, wl, dbl, pairs = {}, {}, {}, 0, 0
    for w in words:
        wl[len(w)] = wl.get(len(w), 0) + 1
        for s in w:
            signs[s] = signs.get(s, 0) + 1
        seq = [EDGE] + w + [EDGE]
        for a, b in zip(seq, seq[1:]):
            nb.setdefault(a, {})
            nb[a][b] = nb[a].get(b, 0) + 1
        for a, b in zip(w, w[1:]):
            pairs += 1
            dbl += a == b
    n = sum(signs.values())
    for s, c in sorted(signs.items(), key=lambda kv: -kv[1]):
        rows.append(("SIGN.share", s, c, n, c / n))
    rows.append(("ENT.h1", "", n, n, entropy(signs)))
    tot = sum(sum(v.values()) for v in nb.values())
    h2 = sum(sum(v.values()) / tot * entropy(v) for v in nb.values()) if tot else 0.0
    rows.append(("ENT.h2", "", tot, tot, h2))
    nw = len(words)
    rows.append(("WL.mean", "", sum(len(w) for w in words), nw, sum(len(w) for w in words) / nw if nw else 0.0))
    for k in range(1, 13):
        rows.append(("WL.share", str(k), wl.get(k, 0), nw, wl.get(k, 0) / nw if nw else 0.0))
    rows.append(("DBL.rate", "", dbl, pairs, dbl / pairs if pairs else 0.0))
    for s, r in sorted(positions(lines, alphabet, comma_space).items(), key=lambda kv: -kv[1][0]):
        occ, ini, med, fin, alone, rel, e2, e3 = r
        rows += [("POS.initial", s, ini, e2, ini / e2 if e2 else 0.0), ("POS.medial", s, med, e3, med / e3 if e3 else 0.0),
                 ("POS.final", s, fin, e2, fin / e2 if e2 else 0.0), ("POS.alone", s, alone, occ, alone / occ)]
    flat = [tuple(w) for _, ws in line_words(lines, alphabet, comma_space) for w in ws]
    blocks = [len(set(flat[i:i + 1000])) / 1000 for i in range(0, len(flat) - 999, 1000)]
    rows.append(("TYPE.ratio", "", len(blocks), len(blocks), sum(blocks) / len(blocks) if blocks else 0.0))
    labels = {tuple(w) for _, ws in line_words([l for l in lines if l["unit"] == "L"], alphabet, comma_space) for w in ws}
    text = {tuple(w) for _, ws in line_words([l for l in lines if l["unit"] == "P"], alphabet, comma_space) for w in ws}
    lw = [tuple(w) for _, ws in line_words([l for l in lines if l["unit"] == "L"], alphabet, comma_space) for w in ws]
    hit = sum(1 for w in lw if w in text)
    rows.append(("LAB.overlap", "", hit, len(lw), hit / len(lw) if lw else 0.0))
    return rows


def behavior_rows(corpus, lines, alphabet, comma_space, kind, value, shuffles, rng, note=""):
    spaces = "comma" if comma_space else "sure"
    out = []
    for m, item, k, n, v in text_measures(lines, alphabet, comma_space):
        lo, hi = wilson(k, n) if m in ("SIGN.share", "WL.share", "DBL.rate", "LAB.overlap") or m.startswith("POS.") else ("", "")
        out.append([corpus, alphabet, spaces, kind, value, m, item, k, n, f"{v:.4f}", lo, hi, "", "",
                    ("small " if n < 200 else "") + note])
    lw = line_words(lines, alphabet, comma_space)
    real = order_measures(lw)
    sh = [order_measures(shuffled(lw, rng)) for _ in range(shuffles)]
    for m, (k, n, v) in real.items():
        lo = hi = ""
        if sh:
            vals = sorted(s[m][2] for s in sh)
            lo, hi = f"{vals[int(0.025 * len(vals))]:.4f}", f"{vals[min(len(vals) - 1, int(0.975 * len(vals)))]:.4f}"
        out.append([corpus, alphabet, spaces, kind, value, m, "", k, n, f"{v:.4f}", "", "", lo, hi,
                    ("small " if n < 200 else "") + note])
    return out


PLACES = ["line-initial", "line-final", "paragraph-first line", "elsewhere"]


def place_lines(lines, place, comma_space=False):
    """P lines cut down to the words in one place: a line's first word, its last, every word of a paragraph's
    first line, or the words of other lines that are neither first nor last."""
    out = []
    for l in lines:
        if l["unit"] != "P" or l.get("sequence"):
            continue
        ws = words_of(l["body"], comma_space)
        if not ws:
            continue
        keep = {"line-initial": ws[:1], "line-final": ws[-1:], "paragraph-first line": ws if l["start"] else [],
                "elsewhere": ws[1:-1] if not l["start"] else []}[place]
        if keep:
            out.append(dict(l, body=".".join(keep)))
    return out


BEHAVIOR_COLS = ["corpus", "alphabet", "spaces", "split", "stratum", "measure", "item", "numerator", "denominator",
                 "value", "low", "high", "shuffle_low", "shuffle_high", "note"]


def write_behaviors(controls=True):
    import random
    rng = random.Random(20261116)
    lines = read_voynich()
    rows = []
    seq = [l for l in lines if l["sequence"]]
    rows.append([CORPUS, "eva", "sure", "pooled", "all", "SEQ.count", "", len(seq),
                 sum(len(words_of(l["body"], False)) for l in seq), str(len(seq)), "", "", "", "", "pages " + " ".join(sorted({l["page"] for l in seq}))])
    for alphabet in ALPHABETS:
        for cs in (False, True):
            for kind, value, ls in strata(lines, SPLITS + ["unit"]):
                n = SHUFFLES if (not cs and kind in ("pooled", "currier")) else 0
                rows += behavior_rows(CORPUS, ls, alphabet, cs, kind, value, n, rng, "" if n else "no shuffles in this stratum")
            for place in PLACES:
                rows += behavior_rows(CORPUS, place_lines(lines, place, cs), alphabet, cs, "place", place, 0, rng,
                                      "words in this place only; order measures do not apply")
    if controls:
        lacks = {"alchemical-herbal": "headings as labels; no manuscript lineation, so a line is a whole paragraph and LINE measures are paragraph openings; letters folded to a-z",
                 "macer": "verse lines; no labels; letters folded to a-z",
                 "ricette": "recipe headings dropped; no lineation, so a line is a whole recipe and LINE measures are recipe openings; letters folded to a-z",
                 "naibbe-pliny": "Greshko's lines; no labels; tables filled from Voynich words, as objected"}
        for name, ls in read_controls().items():
            for cs in (False,):
                rows += behavior_rows(name, ls, "eva", cs, "pooled", "all", SHUFFLES, rng, lacks[name])
    with open(BEHAVIORS, "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/grid.py --behaviors; every measure defined in grid/behavior-definitions.md; low/high a 95% Wilson interval, shuffle_low/high the 2.5th and 97.5th percentiles of 200 shuffles within hand and section blocks\n")
        f.write("\t".join(BEHAVIOR_COLS) + "\n")
        for r in rows:
            f.write("\t".join(map(str, r)) + "\n")
    print(f"behaviors.tsv: {len(rows)} rows")
    return 0


BENCH = ["cth", "ckh", "cph", "cfh"]
STACKED = GRID / "stacked.tsv"


def stacked_signs(word):
    """EVA with each stacked glyph (a bench gallows, c+t+h in the key) one sign, everything else a letter."""
    out, i = [], 0
    while i < len(word):
        for u in BENCH:
            if word.startswith(u, i):
                out.append(u)
                i += len(u)
                break
        else:
            m = re.match(r"@\d+|.", word[i:])
            out.append(m.group(0))
            i += len(m.group(0))
    return out


def write_stacked():
    """Every measure in EVA with the stacked glyphs read as their letters and as one sign, pooled and by
    Currier language; a row for each, marked where the two differ by more than their uncertainty."""
    ALPHABETS["stacked"] = stacked_signs
    lines = read_voynich()
    out, changed = [], 0
    for kind, value, ls in strata(lines, ["currier"]):
        a = {(m, i): (k, n, v) for m, i, k, n, v in text_measures(ls, "eva", False)}
        b = {(m, i): (k, n, v) for m, i, k, n, v in text_measures(ls, "stacked", False)}
        for key in sorted(set(a) | set(b)):
            ka, na, va = a.get(key, (0, 0, 0.0))
            kb, nb_, vb = b.get(key, (0, 0, 0.0))
            if key[0] in ("ENT.h1", "ENT.h2", "WL.mean", "TYPE.ratio"):
                moved = abs(va - vb) > 0.02 * max(abs(va), 1e-9)
                why = "differs by over 2%" if moved else ""
            else:
                la, ha = wilson(ka, na)
                lb, hb = wilson(kb, nb_)
                moved = bool(la and lb) and (float(lb) > float(ha) or float(la) > float(hb))
                why = "95% intervals apart" if moved else ""
            if key[0] == "SIGN.share" and (key[1] in BENCH or key[1] in "cthkpf"):
                why = (why + "; " if why else "") + "a sign the reading itself changes"
            changed += moved
            out.append([kind, value, key[0], key[1], ka, na, f"{va:.4f}", kb, nb_, f"{vb:.4f}", "changed" if moved else "", why])
    with open(STACKED, "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/grid.py --stacked: each measure in EVA with c+t+h read as its letters (eva) and as one sign (stacked), development pages, sure spaces\n")
        f.write("\t".join(["split", "stratum", "measure", "item", "eva_num", "eva_den", "eva", "stacked_num", "stacked_den", "stacked", "changed", "why"]) + "\n")
        for r in out:
            f.write("\t".join(map(str, r)) + "\n")
    print(f"stacked.tsv: {len(out)} rows, {changed} changed beyond their uncertainty")
    return 0


GROUPINGS_FILE = GRID / "groupings.tsv"


def mapped(base, table):
    """An alphabet: base's signs with some renamed by table, the shapes themselves untouched."""
    return lambda w: [table.get(s, s) for s in base(w)]


GROUPINGS = {
    "EVA": (eva_signs, {}, "ZL's letters, one sign each"),
    "Currier": (currier_signs, {}, "ch, sh, the bench gallows and the i runs one sign each"),
    "stacked": (stacked_signs, {}, "EVA with the bench gallows one sign"),
    "gallows-pairs": (eva_signs, {"t": "k", "f": "p"}, "k with t and p with f, the closest contexts in grid.tsv (cosine 0.01 and 0.02); the ring of seventeen signs written four times over, on a held-out page cited in the-sign-grid ticket, writes k, t and f apart, against it"),
    "final-pairs": (eva_signs, {"r": "l", "m": "n"}, "l with r and n with m, final signs swapping on 120 and 11 stems in grid-moves.tsv; that ring writes l and r apart, r twice, against the first"),
    "bench-pairs": (currier_signs, {"sh": "ch", "cph": "cth", "cfh": "ckh"}, "Currier's units with sh as ch and the bench gallows in pairs, the closest contexts among them (0.03 to 0.05)"),
}


def write_groupings():
    lines = read_voynich()
    rows = []
    keep = ("ENT.h1", "ENT.h2", "WL.mean", "TYPE.ratio")
    for name, (base, table, why) in GROUPINGS.items():
        ALPHABETS[name] = mapped(base, table)
        for cs in (False, True):
            tm = {m: (k, n, v) for m, i, k, n, v in text_measures(lines, name, cs) if m in keep and not i}
            om = order_measures(line_words(lines, name, cs))
            signs = len({s for _, w in word_signs(lines, name, cs) for s in w})
            row = [name, "comma" if cs else "sure", signs] + [f"{tm[m][2]:.4f}" for m in keep] + \
                  [f"{om[m][2]:.4f}" for m in ("REP.adjacent", "NEAR.edit1", "LINE.first", "LINE.last")] + [why]
            rows.append(row)
    with open(GROUPINGS_FILE, "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/grid.py --groupings: named groupings over the catalog's shapes, none changing a shape; each measured with the comma kept (sure) and read as a space (comma), development pages\n")
        f.write("\t".join(["grouping", "spaces", "signs"] + list(keep) + ["REP.adjacent", "NEAR.edit1", "LINE.first", "LINE.last", "why"]) + "\n")
        for r in rows:
            f.write("\t".join(map(str, r)) + "\n")
    print(f"groupings.tsv: {len(rows)} rows")
    return 0


SHEETS = GRID / "sheets.tsv"
SHEET_ORDERS = GRID / "sheet-orders.tsv"
ORDERS = ROOT / "pages" / "orders.tsv"


def jaccard(a, b):
    return len(a & b) / len(a | b) if a | b else 0.0


def write_sheets():
    """The vocabulary overlap (Jaccard of word types, sure spaces) of every pair of development pages, and each
    order in orders.tsv scored by the mean overlap of the pages it makes face each other, against all pairs
    in one section and all pairs."""
    lines = read_voynich()
    vocab, meta = {}, {}
    for l in lines:
        if l.get("sequence"):
            continue
        vocab.setdefault(l["page"], set()).update(words_of(l["body"], False))
        meta[l["page"]] = l
    pages = sorted(vocab)
    pair = {}
    with open(SHEETS, "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/grid.py --sheets: Jaccard overlap of word types between every two development pages, sure spaces\n")
        f.write("\t".join(["a", "b", "overlap", "same_section", "same_sheet", "same_hand"]) + "\n")
        for i, a in enumerate(pages):
            for b in pages[i + 1:]:
                j = jaccard(vocab[a], vocab[b])
                pair[(a, b)] = j
                f.write("\t".join([a, b, f"{j:.4f}", str(meta[a]["section"] == meta[b]["section"]),
                                   str(meta[a]["sheet"] == meta[b]["sheet"]), str(meta[a]["hand"] == meta[b]["hand"])]) + "\n")
    def ov(a, b):
        return pair.get((a, b) if a < b else (b, a))
    allp = list(pair.values())
    same = [v for (a, b), v in pair.items() if meta[a]["section"] == meta[b]["section"]]
    out = [["all pairs", len(allp), f"{sum(allp) / len(allp):.4f}", ""],
           ["pairs in one section", len(same), f"{sum(same) / len(same):.4f}", ""]]
    faces = {}
    for r in read_tsv(ORDERS):
        for q in filter(None, (r.get("faces") or "").split(";")):
            if r["page"] in vocab and q in vocab and r["page"] < q:
                faces.setdefault(r["order"], set()).add((r["page"], q))
    for name, fs in sorted(faces.items()):
        vals = [ov(a, b) for a, b in fs]
        out.append([f"facing pages, {name}", len(vals), f"{sum(vals) / len(vals):.4f}" if vals else "",
                    " ".join(f"{a}|{b}:{ov(a, b):.2f}" for a, b in sorted(fs)[:20])])
    with open(SHEET_ORDERS, "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/grid.py --sheets: each order scored by the mean vocabulary overlap of the development pages it makes face each other\n")
        f.write("\t".join(["what", "pairs", "mean_overlap", "pairs_scored"]) + "\n")
        for r in out:
            f.write("\t".join(map(str, r)) + "\n")
    print(f"sheets.tsv: {len(pair)} pairs; sheet-orders.tsv: {len(out)} rows")
    return 0


SPACES = GRID / "spaces.tsv"


def comma_choice(left, right, pos):
    """Space or joined for a comma between the signs left and right: a space where left's last sign is more
    often final than medial and right's first more often initial than medial, by the product of the two
    odds; returns (choice, log odds)."""
    import math
    def share(s, i):
        r = pos.get(s)
        if not r:
            return 0.5, 0.5
        occ, ini, med, fin, alone, rel, e2, e3 = r
        return ((fin if i == "final" else ini) + 0.5) / (e2 + 1), (med + 0.5) / (e3 + 1)
    fl, ml = share(left[-1], "final")
    ir, mr = share(right[0], "initial")
    lo = math.log((fl * ir) / (ml * mr))
    return ("space" if lo > 0 else "joined"), lo


def write_spaces():
    lines = read_voynich()
    pos = positions(lines, "eva", False)
    rows = []
    for l in lines:
        if l["unit"] != "P" or l.get("sequence"):
            continue
        for w in re.split(r"[.\s]+", l["body"]):
            parts = w.split(UNCERTAIN)
            for i in range(len(parts) - 1):
                left, right = eva_signs(parts[i]), eva_signs(parts[i + 1])
                if not left or not right:
                    continue
                ch, lo = comma_choice(left, right, pos)
                rows.append([l["locus"], w, parts[i], parts[i + 1], ch, f"{lo:.3f}",
                             f"{left[-1]} final {pos.get(left[-1], [0, 0, 0, 0])[3]}/{pos.get(left[-1], [1] * 7)[6]}; "
                             f"{right[0]} initial {pos.get(right[0], [0, 0])[1]}/{pos.get(right[0], [1] * 7)[6]}"])
    with open(SPACES, "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/grid.py --spaces: each comma in paragraph text on the development pages, read as a space or not by whether the signs either side keep their usual places (log odds of final-then-initial against medial-then-medial, from positions with the comma kept)\n")
        f.write("\t".join(["locus", "word", "left", "right", "choice", "log_odds", "evidence"]) + "\n")
        for r in rows:
            f.write("\t".join(map(str, r)) + "\n")
    sp = sum(1 for r in rows if r[4] == "space")
    sure = count_words(lines, False)
    print(f"spaces.tsv: {len(rows)} commas, {sp} spaces, {len(rows) - sp} joined; words {sure} with every comma kept, "
          f"{sure + sp} settled, {count_words(lines, True)} with every comma a space")
    return 0


THEORIES = ROOT / "glyphs" / "theories.md"
THEORY_TESTS = GRID / "theory-tests.tsv"
# Each theory's readings as words in EVA; a theory about a shape alone has none, and the counts cannot test it.
THEORY_READINGS = {
    "T1": [["cho", "chey", "chod"]],
    "T5": [["qodeedy"]],
    "T6": [["okchdaim"], ["okeedaim"], ["okacdaim"]],
    "T7": [["soin"], ["sain"], ["saiin"], ["soiin"]],
    "T8": [["qokain"], ["qokaiin"], ["qokiin"], ["qokein"]],
    "T9": [["looin"], ["loain"]],
    "T10": [["tu", "chkcheeu", "du", "dareu", "du", "chckhodu", "teedu"],
            ["ten", "chkcheeen", "den", "dareen", "den", "chckhoden", "teeden"],
            ["tan", "chkcheean", "dan", "darean", "dan", "chckhodan", "teedan"]],
    "T11": [["d@206ol", "@206ar", "ary@206ais", "@206aiin"], ["drol", "rar", "aryrais", "raiin"]],
    "T12": [["saii@208", "qotai@208"], ["saiin", "qotain"]],
    "T13": [["oiin"], ["aiin"], ["oin"], ["ain"]],
    "T14": [["tazain", "zepchy", "chzs", "azg"], ["tamain", "mepchy", "chms", "amg"]],
    "T15": [["vor"], ["aor"], ["ior"]],
    "T16": [["darchedy"], ["dareeedy"], ["dar", "chedy"]],
    "T17": [["cos"], ["sos"], ["shs"]],
    "T18": [["keo"], ["key"]],
    "T19": [["chekeey"], ["ackeey"], ["aekeey"], ["ackcey"]],
}


def place_fit(word, pos):
    """The mean log share, over a word's signs, of each sign standing where it stands (first, middle, last,
    alone): how well the word keeps its signs' usual places. A sign never seen weighs as one in a thousand."""
    import math
    s = eva_signs(word)
    if not s:
        return 0.0
    tot = 0.0
    for i, x in enumerate(s):
        r = pos.get(x)
        if not r:
            tot += math.log(0.001)
            continue
        occ, ini, med, fin, alone, rel, e2, e3 = r
        if len(s) == 1:
            p = alone / occ
        elif i == 0:
            p = ini / e2 if e2 else 0
        elif i == len(s) - 1:
            p = fin / e2 if e2 else 0
        else:
            p = med / e3 if e3 else 0
        tot += math.log(max(p, 0.001))
    return tot / len(s)


def write_theory_tests():
    lines = read_voynich()
    pos = positions(lines, "eva", False)
    freq = {}
    for _, w in word_signs(lines, "eva", False):
        k = "".join(w)
        freq[k] = freq.get(k, 0) + 1
    rows = []
    for t, readings in THEORY_READINGS.items():
        for i, words in enumerate(readings):
            f = sum(freq.get(w, 0) for w in words)
            fit = sum(place_fit(w, pos) for w in words) / len(words)
            rows.append([t, chr(ord("a") + i), " ".join(words), f, f"{fit:.3f}"])
    with open(THEORY_TESTS, "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/grid.py --theories: each reading of glyphs/theories.md as words, how often those words stand on the development pages (the place itself counted where its page is one), and the mean log share of their signs standing where they stand (0 best)\n")
        f.write("\t".join(["theory", "reading", "words", "on_development_pages", "place_fit"]) + "\n")
        for r in rows:
            f.write("\t".join(map(str, r)) + "\n")
    print(f"theory-tests.tsv: {len(rows)} readings of {len(THEORY_READINGS)} theories")
    return 0


WEB = ROOT / "web" / "site" / "data" / "grid.json"
EXAMPLES = ROOT / "web" / "site" / "data" / "examples.json"
FINDING = [
    "The letters follow each other in a very regular way. If you see one letter, you can guess the next about half the time. In Latin or German it’s more like a quarter to a third. So the Voynich isn’t just Latin or German with each letter swapped for a symbol.",
    "Some letters act alike, so they might be related. It doesn’t look like the kind of writing where each symbol is a syllable, though. In that kind, word endings would use letters from several rows, and here they all come from one.",
    "A code called Naibbe, published in 2025, makes Latin about as predictable as the Voynich. But it doesn’t repeat words the way the Voynich does or start lines the way the Voynich does.",
]


def web_data(grid_rows, pos_rows, fam_rows, examples):
    """The grid page's data: the EVA grid's columns, each sign with its places, row and pictures; Currier's
    grid as names; the largest families; the finding."""
    pos = {r["sign"]: r for r in pos_rows if r["alphabet"] == "eva" and r["spaces"] == "sure" and r["split"] == "pooled"}
    cols = {}
    for r in grid_rows:
        if r["alphabet"] != "eva":
            continue
        p = pos.get(r["sign"], {})
        pics = [e["img"] for e in examples.get(r["sign"], [])][:4]
        cols.setdefault(int(r["column"]), []).append({
            "sign": r["sign"], "row": int(r["row"]), "n": int(p.get("n", 0) or 0),
            "initial": float(p.get("initial_share") or 0), "medial": float(p.get("medial_share") or 0),
            "final": float(p.get("final_share") or 0), "alone": float(p.get("alone_share") or 0),
            "nearest": r["nearest"], "pictures": pics})
    currier = {}
    for r in grid_rows:
        if r["alphabet"] == "currier":
            currier.setdefault(int(r["column"]), []).append(r["sign"])
    fams = [{"stem": f["stem"], "endings": f["ending_counts"].split()[:10], "words": int(f["words"]), "pages": int(f["pages"])}
            for f in fam_rows if f["alphabet"] == "eva"][:30]
    return {"finding": FINDING, "columns": [{"column": c, "signs": sorted(s, key=lambda x: -x["n"])} for c, s in sorted(cols.items())],
            "currier": [sorted(v) for _, v in sorted(currier.items())], "families": fams}


def write_web():
    import json
    data = web_data(read_tsv(GRIDFILE), read_tsv(POSITIONS), read_tsv(FAMILIES), json.loads(EXAMPLES.read_text(encoding="utf-8")))
    WEB.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"web/site/data/grid.json: {sum(len(c['signs']) for c in data['columns'])} signs in {len(data['columns'])} columns, {len(data['families'])} families")
    return 0


FAMILIES = GRID / "families.tsv"
GRIDFILE = GRID / "grid.tsv"
MOVES = GRID / "grid-moves.tsv"
STEM = 3          # a family's stem has at least this many signs
ENDINGS = 3       # and at least this many endings
ENDING_MIN = 2    # each ending on at least this many words
GRID_MIN = 100    # a sign in the grid has at least this many occurrences
CUT = 0.35        # clusters are cut at this cosine distance
SWAP_MIN = 10     # two final signs swap in at least this many families to share a row


def families(lines, alphabet, comma_space=False):
    """Kober's triplets: stems of STEM or more signs with ENDINGS or more endings of one or two signs, each
    ending on ENDING_MIN or more words. -> {stem: {ending: (count, pages)}}"""
    seen = {}
    for l, w in word_signs(lines, alphabet, comma_space):
        for k in (1, 2):
            if len(w) - k >= STEM:
                st, en = tuple(w[:-k]), tuple(w[-k:])
                c, pages = seen.setdefault(st, {}).get(en, (0, set()))
                seen[st][en] = (c + 1, pages | {l["page"]})
    out = {}
    for st, ens in seen.items():
        keep = {e: v for e, v in ens.items() if v[0] >= ENDING_MIN}
        if len(keep) >= ENDINGS:
            out[st] = keep
    return out


def cosine(a, b):
    import math
    keys = set(a) | set(b)
    dot = sum(a.get(k, 0) * b.get(k, 0) for k in keys)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return 1 - dot / (na * nb) if na and nb else 1.0


def contexts(lines, alphabet, comma_space=False):
    """sign -> its context vector: the shares of what precedes it, of what follows it, and of its four places."""
    nb = neighbors(lines, alphabet, comma_space)
    pos = positions(lines, alphabet, comma_space)
    vec = {}
    for (a, b), c in nb.items():
        if b != EDGE:
            vec.setdefault(b, {})["<" + a] = vec.setdefault(b, {}).get("<" + a, 0) + c
        if a != EDGE:
            vec.setdefault(a, {})[">" + b] = vec.setdefault(a, {}).get(">" + b, 0) + c
    out = {}
    for s, v in vec.items():
        n = pos.get(s, [0])[0]
        if n < GRID_MIN:
            continue
        prev = sum(c for k, c in v.items() if k[0] == "<") or 1
        nxt = sum(c for k, c in v.items() if k[0] == ">") or 1
        o = {k: c / (prev if k[0] == "<" else nxt) for k, c in v.items()}
        occ, ini, med, fin, alone, rel, e2, e3 = pos[s]
        o.update({"@initial": ini / e2 if e2 else 0, "@final": fin / e2 if e2 else 0, "@alone": alone / occ,
                  "@medial": med / e3 if e3 else 0})
        out[s] = o
    return out


def cluster(vecs, cut=CUT):
    """Average-linkage clustering by cosine distance, merged while the closest pair is under cut.
    -> list of clusters, each a sorted list of signs, largest first."""
    cl = [[s] for s in sorted(vecs)]
    d = {(a, b): cosine(vecs[a], vecs[b]) for a in vecs for b in vecs if a < b}
    def dist(x, y):
        ds = [d[(a, b) if a < b else (b, a)] for a in x for b in y]
        return sum(ds) / len(ds)
    while len(cl) > 1:
        best = min(((dist(cl[i], cl[j]), i, j) for i in range(len(cl)) for j in range(i + 1, len(cl))))
        if best[0] >= cut:
            break
        _, i, j = best
        cl[i] = sorted(cl[i] + cl[j])
        del cl[j]
    return sorted(cl, key=lambda c: (-len(c), c))


def swaps(fams, signs):
    """(a, b) -> the stems where a and b are both one-sign endings, for signs in the grid."""
    out = {}
    for st, ens in fams.items():
        ones = sorted(e[0] for e in ens if len(e) == 1 and e[0] in signs)
        for i, a in enumerate(ones):
            for b in ones[i + 1:]:
                out.setdefault((a, b), []).append(st)
    return out


def rows_from(sw, signs, least=SWAP_MIN):
    """Rows: signs joined where they swap at a word's end in `least` or more families."""
    parent = {s: s for s in signs}
    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for (a, b), st in sorted(sw.items()):
        if len(st) >= least:
            parent[find(a)] = find(b)
    groups = {}
    for s in signs:
        groups.setdefault(find(s), []).append(s)
    return sorted((sorted(g) for g in groups.values()), key=lambda g: (-len(g), g))


def write_grid():
    lines = read_voynich()
    fam_rows, grid_rows, move_rows = [], [], []
    for alphabet in ALPHABETS:
        fams = families(lines, alphabet)
        for st, ens in sorted(fams.items(), key=lambda kv: -sum(v[0] for v in kv[1].values())):
            pages = set().union(*(v[1] for v in ens.values()))
            fam_rows.append([alphabet, "".join(st), len(ens), sum(v[0] for v in ens.values()),
                             " ".join(f"{''.join(e)}:{v[0]}" for e, v in sorted(ens.items(), key=lambda kv: -kv[1][0])),
                             len(pages), " ".join(sorted(pages)[:12])])
        vecs = contexts(lines, alphabet)
        cols = cluster(vecs)
        sw = swaps(fams, set(vecs))
        rows = rows_from(sw, sorted(vecs))
        col_of = {s: i + 1 for i, c in enumerate(cols) for s in c}
        row_of = {s: i + 1 for i, r in enumerate(rows) for s in r}
        for (a, b), st in sorted(sw.items(), key=lambda kv: -len(kv[1])):
            if len(st) >= SWAP_MIN:
                move_rows.append([alphabet, a, b, len(st), col_of[a], col_of[b],
                                  "same column" if col_of[a] == col_of[b] else "joined into one row across columns",
                                  " ".join("".join(s) for s in st[:8])])
        for s in sorted(vecs, key=lambda s: (col_of[s], row_of[s], s)):
            near = sorted((cosine(vecs[s], vecs[t]), t) for t in vecs if t != s)[:3]
            grid_rows.append([alphabet, s, col_of[s], row_of[s], " ".join(cols[col_of[s] - 1]), " ".join(rows[row_of[s] - 1]),
                              " ".join(f"{t}:{d:.2f}" for d, t in near)])
    def write(path, head, cols_, rows_):
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(head + "\n" + "\t".join(cols_) + "\n")
            for r in rows_:
                f.write("\t".join(map(str, r)) + "\n")
    write(FAMILIES, f"# written by tools/grid.py --grid: Kober's families on the development pages, sure spaces, sequences and ? words out: a stem of {STEM}+ signs with {ENDINGS}+ endings of one or two signs, each on {ENDING_MIN}+ words",
          ["alphabet", "stem", "endings", "words", "ending_counts", "pages", "some_pages"], fam_rows)
    write(GRIDFILE, f"# written by tools/grid.py --grid: signs of {GRID_MIN}+ occurrences; column = average-linkage cluster of context vectors (what precedes, what follows, the four places) cut at cosine {CUT}; row = signs that swap as one-sign endings of the same stem in {SWAP_MIN}+ families (Ventris's rows); nearest = the three closest signs by context",
          ["alphabet", "sign", "column", "row", "column_signs", "row_signs", "nearest"], grid_rows)
    write(MOVES, f"# written by tools/grid.py --grid: every pair of signs the families joined into one row, with the number of stems they swap on and some of those stems",
          ["alphabet", "a", "b", "families", "column_a", "column_b", "what it did", "some_stems"], move_rows)
    print(f"families.tsv: {len(fam_rows)} families; grid.tsv: {len(grid_rows)} signs; grid-moves.tsv: {len(move_rows)} joins")
    return 0


DEFINITIONS = GRID / "behavior-definitions.md"
EXPERIMENTS = GRID / "experiments.tsv"
BEHAVIORS = GRID / "behaviors.tsv"


def defined_measures(text):
    """The measure ids of behavior-definitions.md's table: its first cells written as `ID`."""
    return set(re.findall(r"^\| `([A-Z0-9]+\.[a-z0-9]+)` \|", text, flags=re.M))


def check_records(defined, experiments, behaviors):
    """Every measure in behaviors.tsv defined; every experiment with its question, prediction, comparison,
    rejection condition and data; a result only on an experiment that had all five first."""
    bad = []
    for b in behaviors:
        if b.get("measure") not in defined:
            bad.append(f"behaviors: {b.get('measure')} has no definition in behavior-definitions.md")
    for e in experiments:
        for col in ("question", "prediction", "comparison", "rejection", "data"):
            if not (e.get(col) or "").strip():
                bad.append(f"experiment {e.get('id')}: no {col}")
        if (e.get("result") or "").strip() and not (e.get("output") or "").strip():
            bad.append(f"experiment {e.get('id')}: a result with no output version")
    return bad


def check():
    bad = []
    if DEFINITIONS.exists():
        bad += check_records(defined_measures(DEFINITIONS.read_text(encoding="utf-8")), read_tsv(EXPERIMENTS), read_tsv(BEHAVIORS))
    meta = {r["page"]: r["set"] for r in read_tsv(HOLDOUT)}
    lines = read_voynich()
    for l in lines:
        if meta.get(l["page"]) != "development":
            bad.append(f"{l['locus']}: counted, but its page is not a development page")
    pages = {f.stem for f in TEXT.glob("*.txt")}
    for p in pages - set(meta):
        bad.append(f"{p}: in text/ but not in holdout.tsv")
    for name, ls in read_controls().items():
        if count_words(ls) < 5000:
            bad.append(f"{name}: {count_words(ls)} words, under the 5,000 a control needs")
    for b in bad[:40]:
        print("FAIL", b)
    print(f"check: {len(bad)} faults ({count_words(lines)} words on {len({l['page'] for l in lines})} development pages; "
          + ", ".join(f"{k} {count_words(v)}" for k, v in read_controls().items()) + ")")
    return 1 if bad else 0


def self_test():
    fails = 0
    def expect(name, ok):
        nonlocal fails
        if not ok:
            fails += 1
            print("FAIL", name)
    expect("Currier's units read ch, sh, the bench gallows and the i runs as one sign each",
           currier_signs("qockhey") == ["q", "o", "ckh", "e", "y"] and currier_signs("daiin") == ["d", "a", "iin"]
           and currier_signs("shcthy") == ["sh", "cth", "y"] and currier_signs("aiiin") == ["a", "iiin"])
    expect("EVA reads one sign a letter, a rare character one sign", eva_signs("pod@182ey") == ["p", "o", "d", "@182", "e", "y"])
    expect("markup comes out and alternatives take their first reading",
           clean("<%>q[a:o]r.ch{cthh}y<->dal<$>") == "qar.chcthhy.dal" and clean("poda{i@182;h}ey") == "podai@182hey")
    expect("a comma is an uncertain space, read either way",
           words_of("o,l.chedy") == ["o", "l", "chedy"] and words_of("o,l.chedy", comma_space=False) == ["ol", "chedy"])
    page = "<f9v>    <! $Q=A>\n<f9v.1,@P0>     <%>fachys.ykal<!@254;>\n<f9v.2,+P0>     dal.oteo<$>\n<f9v.3,@Lz>     otaly\n"
    ls = read_page("f9v", page, {"hand": "1", "currier": "A", "section": "H", "sheet": "A1"})
    expect("a page keeps its loci, units and paragraph marks",
           [(l["locus"], l["unit"], l["start"], l["end"]) for l in ls] == [("f9v.1", "P", True, False), ("f9v.2", "P", False, True), ("f9v.3", "L", False, False)]
           and ls[0]["hand"] == "1")
    expect("a locus of one-sign words only is a sequence, not words, as Zandbergen counts",
           [l["sequence"] for l in read_page("f49v", "<f49v.1,@L0>   k\n<f49v.2,@P0>   o.l.d\n<f49v.3,+P0>  o.dal\n", {})] == [True, True, False])
    expect("a locus marked with a slash, as fRos.110, is read",
           [l["locus"] for l in read_page("fRos", "<fRos.110,/L0>    <!3:20>chdain\n", {})] == ["fRos.110"])
    expect("a final page is never counted", all(l["page"] for l in read_voynich())
           and not any(r["set"] == "final" and r["page"] in {l["page"] for l in read_voynich()} for r in read_tsv(HOLDOUT)))
    expect("a control heading is a label and its letters are folded",
           read_alchemical("@section 3 {tt}\n  Herba Iuncus {= x}.\n@section 3 {p1}\n  Accipe folia.\n")
           == [control_line("Herba Iuncus .", "ahl.1", "L", False), control_line("Accipe folia.", "ahl.2", "P", True)]
           and control_line("Herba", "x")["body"] == "herba")
    expect("a drop capital joins the line after it",
           [l["body"] for l in read_ricette("preface\nI.\nS\ne vuoli fare\n")] == ["se.uuoli.fare"])
    two = [{"body": "qokedy.dy", "sequence": False, "hand": "1", "currier": "A", "section": "H", "sheet": "A1"},
           {"body": "o.l.d", "sequence": True, "hand": "1", "currier": "A", "section": "H", "sheet": "A1"},
           {"body": "ch?y", "sequence": False, "hand": "2", "currier": "B", "section": "B", "sheet": "B1"}]
    p = positions(two, "eva", False)
    expect("a sign's places count first, middle and last, and a sequence and a ? word are left out",
           p["q"][:5] == [1, 1, 0, 0, 0] and p["y"][:5] == [2, 0, 0, 2, 0] and p["d"][:5] == [2, 1, 1, 0, 0]
           and "l" not in p and "c" not in p)
    nb = neighbors(two, "currier", False)
    expect("neighbours mark a word's edges and read Currier's units", nb[(EDGE, "q")] == 1 and nb[("y", EDGE)] == 2 and nb[("o", "k")] == 1)
    expect("strata give pooled and then each split's values", [(k, v) for k, v, _ in strata(two, ["hand"])] == [("pooled", "all"), ("hand", "1"), ("hand", "2")])
    expect("edit distance counts sign edits and caps", edits(list("qokedy"), list("qokeedy")) == 1
           and edits(["ch", "e", "y"], ["sh", "e", "y"]) == 1 and edits(list("dal"), list("qokeedy")) == 3)
    expect("Jensen-Shannon distance is 0 for one distribution and 1 for two apart",
           js_distance({"a": 2}, {"a": 5}) == 0.0 and abs(js_distance({"a": 1}, {"b": 1}) - 1.0) < 1e-9)
    expect("a Wilson interval holds its share", wilson(50, 100) == ("0.4038", "0.5962"))
    rep = [({"unit": "P", "start": True}, [list("dy"), list("dy"), list("dy"), list("qoky")]),
           ({"unit": "L", "start": False}, [list("otal")])]
    om = order_measures(rep)
    expect("repeats, runs and one-edit neighbours are counted in a line",
           om["REP.adjacent"][:2] == (2, 3) and om["REP.run3"][:2] == (1, 2) and om["NEAR.edit1"][0] == 0)
    import random
    lw = [({"hand": "1", "section": "H"}, [["a"], ["b"]]), ({"hand": "2", "section": "B"}, [["c"]])]
    sh = shuffled(lw, random.Random(1))
    expect("a shuffle keeps line lengths and moves words only within their hand and section block",
           [len(ws) for _, ws in sh] == [2, 1] and sh[1][1] == [["c"]] and sorted(map(tuple, sh[0][1])) == [("a",), ("b",)])
    pl = [{"unit": "P", "start": True, "body": "a.b.c"}, {"unit": "P", "start": False, "body": "d.e.f"}]
    expect("place strata cut lines to the words in that place",
           [l["body"] for l in place_lines(pl, "line-initial")] == ["a", "d"] and [l["body"] for l in place_lines(pl, "elsewhere")] == ["e"]
           and [l["body"] for l in place_lines(pl, "paragraph-first line")] == ["a.b.c"])
    expect("a stacked glyph is one sign and ch stays two letters", stacked_signs("chckhy") == ["c", "h", "ckh", "y"])
    expect("a grouping renames signs without touching the shapes",
           mapped(eva_signs, {"t": "k"})("qotedy") == ["q", "o", "k", "e", "d", "y"] and eva_signs("qotedy")[2] == "t")
    pz = {"y": [100, 5, 5, 90, 0, 0, 95, 50], "q": [100, 95, 5, 0, 0, 0, 100, 50], "e": [100, 1, 95, 1, 0, 0, 100, 99]}
    expect("a comma after a final sign and before an initial one is a space; between medial signs it is joined",
           comma_choice(["d", "y"], ["q", "o"], pz)[0] == "space" and comma_choice(["k", "e"], ["e", "y"], pz)[0] == "joined")
    expect("a word keeping its signs' usual places fits better than one breaking them",
           place_fit("qy", pz) > place_fit("yq", pz))
    wd = web_data([{"alphabet": "eva", "sign": "q", "column": "2", "row": "3", "nearest": "s:0.36"},
                   {"alphabet": "currier", "sign": "ch", "column": "1", "row": "1", "nearest": ""}],
                  [{"alphabet": "eva", "spaces": "sure", "split": "pooled", "sign": "q", "n": "10", "initial_share": "0.98",
                    "medial_share": "0.02", "final_share": "0", "alone_share": "0"}],
                  [{"alphabet": "eva", "stem": "qoke", "ending_counts": "dy:5 y:3", "words": "8", "pages": "2"}],
                  {"q": [{"img": "data/examples/1.jpg"}]})
    expect("every sign on the grid page has its picture and places",
           wd["columns"][0]["signs"][0]["pictures"] == ["data/examples/1.jpg"] and wd["columns"][0]["signs"][0]["initial"] == 0.98
           and wd["currier"] == [["ch"]] and wd["families"][0]["stem"] == "qoke")
    expect("vocabulary overlap is shared types over all types", jaccard({"a", "b"}, {"b", "c"}) == 1 / 3 and jaccard(set(), set()) == 0.0)
    fl = [{"body": ".".join(["qoked" + e for e in ("y", "y", "ar", "ar", "al", "al", "o")]), "sequence": False, "page": "f1r"}]
    fm = families(fl, "eva")
    expect("a family is a stem of three or more signs with three or more endings, each on two or more words",
           list(fm) == [tuple("qoked")] and sorted("".join(e) for e in fm[tuple("qoked")]) == ["al", "ar", "y"])
    vec = {"a": {">x": 1.0}, "b": {">x": 0.9, ">y": 0.1}, "c": {">z": 1.0}}
    expect("signs with like contexts cluster and unlike ones stay apart", cluster(vec) == [["a", "b"], ["c"]])
    sw = {("y", "l"): [("s",)] * 12, ("y", "r"): [("s",)] * 3}
    expect("two final signs swapping in enough families share a row, too few do not",
           rows_from(sw, ["l", "r", "y"]) == [["l", "y"], ["r"]])
    defs = defined_measures("| Measure | x |\n| `ENT.h2` | signs |\n| `POS.final` | a sign |\n")
    exp = {"id": "E1", "question": "q", "prediction": "p", "comparison": "c", "rejection": "r", "data": "d", "result": "", "output": ""}
    expect("a defined measure and a full experiment pass",
           defs == {"ENT.h2", "POS.final"} and check_records(defs, [exp], [{"measure": "ENT.h2"}]) == [])
    expect("a measure with no definition fails", check_records(defs, [], [{"measure": "ENT.h3"}]) != [])
    expect("an experiment with no prediction fails", check_records(defs, [dict(exp, prediction="")], []) != [])
    expect("an experiment with no rejection condition fails", check_records(defs, [dict(exp, rejection=" ")], []) != [])
    expect("a result with no output version fails", check_records(defs, [dict(exp, result="held")], []) != [])
    print(f"self-test: {fails} failures")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--counts", action="store_true", help="write grid/positions.tsv and grid/neighbors.tsv")
    ap.add_argument("--behaviors", action="store_true", help="write grid/behaviors.tsv, the Voynich and the controls")
    ap.add_argument("--grid", action="store_true", help="write grid/families.tsv, grid/grid.tsv and grid/grid-moves.tsv")
    ap.add_argument("--stacked", action="store_true", help="write grid/stacked.tsv, every measure with the stacked glyphs read both ways")
    ap.add_argument("--groupings", action="store_true", help="write grid/groupings.tsv, the named groupings measured")
    ap.add_argument("--sheets", action="store_true", help="write grid/sheets.tsv and grid/sheet-orders.tsv")
    ap.add_argument("--spaces", action="store_true", help="write grid/spaces.tsv, each comma settled")
    ap.add_argument("--theories", action="store_true", help="write grid/theory-tests.tsv, each reading of glyphs/theories.md weighed")
    ap.add_argument("--web", action="store_true", help="write web/site/data/grid.json for grid.html")
    ap.add_argument("--no-controls", action="store_true", help="with --behaviors: the Voynich only")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.counts:
        return write_counts()
    if a.grid:
        return write_grid()
    if a.stacked:
        return write_stacked()
    if a.groupings:
        return write_groupings()
    if a.sheets:
        return write_sheets()
    if a.spaces:
        return write_spaces()
    if a.theories:
        return write_theory_tests()
    if a.web:
        return write_web()
    if a.behaviors:
        return write_behaviors(controls=not a.no_controls)
    if a.check:
        return check()
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
