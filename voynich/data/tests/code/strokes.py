"""Pen strokes: is most of the Voynich script c-curves and i-strokes, and is that unusual for a 1400s hand?

    python -I voynich/tools/strokes.py --letters    # strokes/letters.tsv: each letter by the stroke it starts with, Voynich and 1400s texts
    python -I voynich/tools/strokes.py --gallows    # strokes/gallows.tsv: what follows k, t, p and f, on two halves of the working pages
    python -I voynich/tools/strokes.py --ink        # strokes/ink.tsv: the ink itself, cut into strokes, Voynich pages beside the Erbario
    python -I voynich/tools/strokes.py --web        # web/site/strokes.html from the three tables
    python -I voynich/tools/strokes.py --self-test

Asked 23 November 2026, 5:43pm, after a Reddit post ("Are most Voynich glyphs just c and i strokes with
modifiers?", r/voynich, u/lit1337) found about 69% c, 21% i and 9.5% gallows in both Currier languages and
asked whether anyone had held that against real 1400s cursive.

Three measures, each run the same way on both sides:

1. Letters. Every letter is put in the class of the stroke the pen starts it with: a c-curve (a bowl open to
   the right), an i-stroke (a short straight downstroke, a minim), or a tall stroke (the Voynich gallows; in a
   Latin hand the ascenders and descenders of b, f, h, k, l, long s and p). The Voynich map follows Currier
   (1976): o, d, y, s, a and the c and h of ch begin with a c-curve, i, n, m, l, r, j with an i-stroke. The
   Latin map follows how humanistic cursive builds its letters: a, c, d, e, g, o, q from a c-bowl; i, m, n,
   r, t, u, v, x, y, z from minims. The 1400s texts are the Erbario's own words as its scribe wrote them
   (erbario/erbario-text.tsv, abbreviations kept, supplied letters left out), the Latin alchemical herbal,
   Macer, and the Italian recipes, the controls the letter patterns page uses.
2. Gallows. What sign follows each of k, t, p and f, as a share, compared pair by pair (Pearson r over the
   union of next signs), on the even and the odd working pages separately so a pairing found on one half is
   checked on the other. The test pages are not read.
3. Ink. The page photographs themselves: the ink thresholded, scaled to one letter size (the x-height taken as
   the line pitch over 3, 4 and 5 in turn, each run reported, as the two scripts space their lines differently), thinned to a one-pixel skeleton and cut at every junction into strokes. Each stroke longer than 0.4 x-height is a c-curve (bulging left), a reversed curve (bulging right), an arch or a cup (bulging up or
   down), a closed loop, a minim (straight, within 35 degrees of upright) or a flat straight. Strokes are
   weighed by their length. The Voynich is read inside its traced line boxes (glyphs/lines.tsv); the Erbario
   (Penn LJS 419, northern Italy, 1400s, "humanistic cursive script") inside text blocks set by eye on four
   text-heavy pages, below.
"""

import argparse
import csv
import json
import math
import pathlib
import random
import re
import sys
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))  # appended: tools/calendar.py must not hide the standard library's calendar
import grid  # noqa: E402

OUT = ROOT / "strokes"
WEB = ROOT / "web" / "site" / "strokes.html"
ERBARIO_TEXT = ROOT / "erbario" / "erbario-text.tsv"
PAGES = ROOT / "pages" / "pages.tsv"
LINES = ROOT / "glyphs" / "lines.tsv"

# --- 1. letters -------------------------------------------------------------------------------------------

VOYNICH_START = {}
for ch in "oadyshce":
    VOYNICH_START[ch] = "c-curve"
for ch in "inmlrjq":
    VOYNICH_START[ch] = "i-stroke"
for ch in "ktpf":
    VOYNICH_START[ch] = "tall"
LATIN_START = {}
for ch in "acdegoq":
    LATIN_START[ch] = "c-curve"
for ch in "ijmnrtuvwxyz":
    LATIN_START[ch] = "i-stroke"
for ch in "bfhklsp":
    LATIN_START[ch] = "tall"
CLASSES = ["c-curve", "i-stroke", "tall", "other"]


def erbario_words():
    """The Erbario's words as its scribe wrote them: brackets (supplied letters, [hidden], [?]) out, marks of
    abbreviation off the letters, j and v kept as letters."""
    out = []
    for r in grid.read_tsv(ERBARIO_TEXT):
        t = re.sub(r"\[[^\]]*\]", " ", r["transcription"])
        t = unicodedata.normalize("NFD", t.lower())
        t = "".join(c for c in t if not unicodedata.combining(c))
        out.append(re.sub(r"[^a-z]+", " ", t))
    return " ".join(out).split()


def class_counts(letters, table):
    n = {c: 0 for c in CLASSES}
    for ch in letters:
        n[table.get(ch, "other")] += 1
    return n


def voynich_letters(lines, currier=None):
    out = []
    for l in lines:
        if currier and l["currier"] != currier:
            continue
        for w in grid.words_of(l["body"], comma_space=False):
            out += [c for c in grid.eva_signs(w) if not c.startswith("@") and c != "?"]
    return out


def latin_letters(lines):
    return [c for l in lines for c in l["body"] if c.isalpha()]


def write_letters():
    lines = grid.read_voynich()
    ctl = grid.read_controls()
    rows = []
    for name, letters, table in [
            ("Voynich, all working pages", voynich_letters(lines), VOYNICH_START),
            ("Voynich, Currier A", voynich_letters(lines, "A"), VOYNICH_START),
            ("Voynich, Currier B", voynich_letters(lines, "B"), VOYNICH_START),
            ("Erbario, as written (Italian and Latin, 1400s)", list("".join(erbario_words())), LATIN_START),
            ("Alchemical herbal (Latin)", latin_letters(ctl["alchemical-herbal"]), LATIN_START),
            ("Macer, De viribus herbarum (Latin)", latin_letters(ctl["macer"]), LATIN_START),
            ("LVII Ricette (Italian)", latin_letters(ctl["ricette"]), LATIN_START)]:
        n = class_counts(letters, table)
        tot = sum(n.values())
        rows.append({"text": name, "letters": tot, **{c: f"{n[c] / tot:.4f}" for c in CLASSES}})
    write_tsv(OUT / "letters.tsv", rows, "# written by tools/strokes.py --letters; each letter by the stroke it starts with; "
              "Voynich: ZL 3b working pages, EVA, commas kept inside words")
    for r in rows:
        print(r)


# --- 2. gallows -------------------------------------------------------------------------------------------

GALLOWS = ["k", "t", "p", "f"]
PAIRS = [("k", "t"), ("p", "f"), ("k", "f"), ("t", "p"), ("k", "p"), ("t", "f")]


def next_profiles(lines):
    prof = {g: {} for g in GALLOWS}
    for l in lines:
        for w in grid.words_of(l["body"], comma_space=False):
            s = grid.eva_signs(w)
            for i, c in enumerate(s):
                if c in prof:
                    nxt = s[i + 1] if i + 1 < len(s) else "#"
                    prof[c][nxt] = prof[c].get(nxt, 0) + 1
    return prof


def pearson(a, b):
    ta, tb = sum(a.values()), sum(b.values())
    if not ta or not tb:
        return float("nan")
    keys = sorted(set(a) | set(b))
    x = [a.get(k, 0) / ta for k in keys]
    y = [b.get(k, 0) / tb for k in keys]
    mx, my = sum(x) / len(x), sum(y) / len(y)
    num = sum((i - mx) * (j - my) for i, j in zip(x, y))
    den = math.sqrt(sum((i - mx) ** 2 for i in x) * sum((j - my) ** 2 for j in y))
    return num / den if den else float("nan")


def write_gallows():
    lines = grid.read_voynich()
    pages = sorted({l["page"] for l in lines}, key=lambda p: [l["page"] for l in lines].index(p))
    half = {p: ("even" if i % 2 == 0 else "odd") for i, p in enumerate(pages)}
    rows = []
    for cur in ["all", "A", "B"]:
        for part in ["both", "even", "odd"]:
            sel = [l for l in lines if (cur == "all" or l["currier"] == cur) and (part == "both" or half[l["page"]] == part)]
            prof = next_profiles(sel)
            for a, b in PAIRS:
                rows.append({"currier": cur, "pages": part, "pair": f"{a}~{b}", "n_a": sum(prof[a].values()),
                             "n_b": sum(prof[b].values()), "r": f"{pearson(prof[a], prof[b]):.3f}"})
            for g in GALLOWS:
                tot = sum(prof[g].values())
                top = sorted(prof[g].items(), key=lambda x: -x[1])[:4]
                rows.append({"currier": cur, "pages": part, "pair": f"{g} then", "n_a": tot, "n_b": "",
                             "r": " ".join(f"{k}:{v / tot:.3f}" for k, v in top) if tot else ""})
    write_tsv(OUT / "gallows.tsv", rows, "# written by tools/strokes.py --gallows; ZL 3b working pages, EVA; even and odd are "
              "alternate working pages in book order; r is Pearson over the shares of each next sign, # a word's end")
    for r in rows:
        if r["pages"] == "both" or "~" in r["pair"]:
            print(r)


# --- 3. ink -----------------------------------------------------------------------------------------------

# Erbario text blocks, set by eye on OPenn's web JPEGs (1415 x 1800): x0, y0, x1, y1
ERBARIO_BLOCKS = [
    ("67v", "sources/erbario/0265_0137_web.jpg", (290, 1150, 1340, 1780)),
    ("39v", "sources/erbario/0265_0081_web.jpg", (263, 1253, 1314, 1678)),
    ("76v", "sources/erbario/0265_0155_web.jpg", (263, 1132, 1334, 1688)),
    ("38v", "sources/erbario/0265_0079_web.jpg", (283, 1223, 1354, 1617)),
]
# Dated Gothic hands from e-codices, each with its catalog's date, place and script, added 23 November 2026 after
# Ad Fontes (Univ. Zurich), "The History of Scripts": Gothic scripts break their arches into separate strokes, humanist
# scripts went back to round ones, so the Erbario's humanistic cursive is the roundest kind of 1400s hand to compare with.
HANDS_DIR = ROOT / "sources" / "hands"
HANDS_TSV = HANDS_DIR / "hands.tsv"
HANDS = [
    ("kbt-y012", "Frauenfeld, Kantonsbibliothek Thurgau, Y 12", "1407", "Diocese of Constance", "Gothic book cursive"),
    ("csg-0794", "St. Gallen, Stiftsbibliothek, Cod. Sang. 794", "1422", "St. Gallen", "between bastarda and Gothic book cursive"),
    ("ubb-F-IV-0044", "Basel, Universitätsbibliothek, F IV 44", "1425", "", "Gothic cursive"),
    ("csg-0625", "St. Gallen, Stiftsbibliothek, Cod. Sang. 625", "1454", "Dürnstein", "bastarda"),
    ("zbz-Ms-Rh-0015", "Zürich, Zentralbibliothek, Ms. Rh. 15", "about 1350", "Zürich", "textura"),
]
HAND_PAGES = (0.35, 0.65)  # the canvases this far through each manuscript
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:130.0) Gecko/20100101 Firefox/130.0"


def fetch_hands():
    """Download HAND_PAGES of each manuscript in HANDS from e-codices' IIIF server, 1600 pixels wide, into
    sources/hands/, and list them with their SHA-256 in sources/hands/hands.tsv."""
    import hashlib
    import urllib.request

    def get(url):
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120) as r:
            return r.read()
    HANDS_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for mid, shelf, date, place, script in HANDS:
        m = json.loads(get(f"https://www.e-codices.unifr.ch/metadata/iiif/{mid}/manifest.json"))
        cs = m["sequences"][0]["canvases"]
        for frac in HAND_PAGES:
            c = cs[int(len(cs) * frac)]
            url = c["images"][0]["resource"]["service"]["@id"] + "/full/1600,/0/default.jpg"
            data = get(url)
            f = HANDS_DIR / f"{mid}_{c['label']}.jpg"
            f.write_bytes(data)
            rows.append({"manuscript": mid, "shelfmark": shelf, "date": date, "place": place, "script": script,
                         "page": c["label"], "file": f.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(data).hexdigest(),
                         "image": url})
            print(f.name, len(data))
    write_tsv(HANDS_TSV, rows, "# written by tools/strokes.py --fetch-hands; dated Gothic hands from e-codices (public), the script as "
              "each manuscript's e-codices summary names it; images 1600 px wide")


def hand_crops(np, Image, ink_mask_fn):
    """Each downloaded Gothic page cut to its text block: the rows and columns whose ink is at least a fifth of the
    densest, first to last."""
    from skimage import filters, morphology as morph
    for r in grid.read_tsv(HANDS_TSV):
        im = np.asarray(Image.open(ROOT / r["file"]).convert("L"), dtype=float) / 255
        dark = morph.remove_small_objects(im < 0.3, 20000)  # the black background and the binding round the page
        im = np.where(morph.binary_dilation(dark, morph.disk(15)), np.median(im), im)
        m = morph.remove_small_objects(ink_mask_fn(im, np, filters, morph), 30)
        lab, n = __import__("scipy.ndimage", fromlist=["x"]).label(m)
        sizes = np.bincount(lab.ravel())
        m = m & (sizes[lab] < 4000)  # stains, holes and edges, not letters

        def span(v):
            v = np.convolve(v, np.ones(25) / 25, "same")
            idx = np.nonzero(v >= 0.25 * v.max())[0]
            return int(idx[0]), int(idx[-1]) + 1
        y0, y1 = span(m.sum(1).astype(float))
        x0, x1 = span(m.sum(0).astype(float))
        yield f"{r['manuscript']} {r['page']}", f"{r['shelfmark']} ({r['date']}, {r['script']})", im[y0:y1, x0:x1]


INK_KINDS = ["c-curve", "reversed curve", "arch", "cup", "loop", "minim", "flat straight"]
XH = 20.0          # pixels: every crop is scaled so its x-height (the height of a short letter like o) is this
MIN_LEN = 8.0      # pixels at that scale (0.4 x-height): shorter skeleton pieces are joins, dots and spurs, left out
LONG_FLAT = 40.0   # pixels at that scale (two x-heights): longer flat straights are strike-outs and rules, left out
LONG_UPRIGHT = 60.0  # pixels at that scale (three x-heights): longer upright straights are ruling lines, left out
STRAIGHT = 0.9     # chord over arc at or above this is straight
UPRIGHT = 35.0     # a straight stroke within this many degrees of upright is a minim


def ink_mask(gray, np, filters, morph):
    t = filters.threshold_sauvola(gray, window_size=31, k=0.25)
    m = (gray < t) & (gray < np.percentile(gray, 60))
    m = morph.remove_small_objects(m, 30)
    return morph.remove_small_holes(m, 12)


def line_pitch(mask, np):
    """Baseline-to-baseline spacing of a text crop: the first peak of the autocorrelation of its ink rows."""
    r = mask.sum(1).astype(float)
    r -= r.mean()
    ac = np.correlate(r, r, "full")[len(r) - 1:]
    lo = next((i for i in range(2, len(ac) - 1) if ac[i] < ac[i - 1] and ac[i] <= ac[i + 1]), None)
    if lo is None:
        return None
    hi = lo + int(np.argmax(ac[lo:len(ac) // 2])) if len(ac) // 2 > lo else None
    return float(hi) if hi else None


def walk(pix):
    """Order one skeleton piece's pixels: from an end, or for a closed loop from its top."""
    s = set(pix)

    def nbrs(p):
        y, x = p
        return [(y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy or dx) and (y + dy, x + dx) in s]
    ends = [p for p in pix if len(nbrs(p)) == 1]
    closed = not ends
    start = min(pix) if closed else min(ends)
    path, seen = [start], {start}
    while True:
        nxt = [q for q in nbrs(path[-1]) if q not in seen]
        if not nxt:
            break
        nxt.sort(key=lambda q: abs(q[0] - path[-1][0]) + abs(q[1] - path[-1][1]))
        path.append(nxt[0])
        seen.add(nxt[0])
    return path, closed


def kind_of(path, closed):
    arc = sum(math.dist(a, b) for a, b in zip(path, path[1:]))
    if closed and len(path) > 8:
        return "loop", arc
    (y0, x0), (y1, x1) = path[0], path[-1]
    chord = math.hypot(y1 - y0, x1 - x0)
    if arc == 0:
        return None, 0
    if chord / arc >= STRAIGHT:
        ang = math.degrees(math.atan2(abs(x1 - x0), abs(y1 - y0)))
        return ("minim" if ang <= UPRIGHT else "flat straight"), arc
    # orient the chord: top to bottom when upright-ish, left to right when flat-ish
    if abs(y1 - y0) >= abs(x1 - x0):
        if y0 > y1:
            (y0, x0), (y1, x1) = (y1, x1), (y0, x0)
    elif x0 > x1:
        (y0, x0), (y1, x1) = (y1, x1), (y0, x0)
    dx, dy = x1 - x0, y1 - y0
    far = max(path, key=lambda p: abs(dx * (p[0] - y0) - dy * (p[1] - x0)))
    cross = dx * (far[0] - y0) - dy * (far[1] - x0)
    if abs(y1 - y0) >= abs(x1 - x0):
        return ("c-curve" if cross > 0 else "reversed curve"), arc
    return ("arch" if cross < 0 else "cup"), arc


def strokes_of(gray, np, ndi, filters, morph, transform, per_pitch=4.0):
    """The strokes of one crop as (kind, length in pixels, path), after scaling its x-height to XH pixels; also the
    crop's own x-height, the scaled image, and the share of the skeleton the measured strokes cover."""
    m = ink_mask(gray, np, filters, morph)
    pitch = line_pitch(m, np)
    if not pitch:
        return [], None, None, 0.0
    p = pitch / per_pitch  # the x-height taken as a fixed share of the line pitch; run at 3, 4 and 5
    g = transform.rescale(gray, XH / p, anti_aliasing=True, preserve_range=True)
    m = ink_mask(g, np, filters, morph)
    sk = morph.skeletonize(m)
    deg = ndi.convolve(sk.astype(int), np.ones((3, 3), int), mode="constant") - 1
    junction = sk & (deg >= 3)
    cut = sk & ~ndi.binary_dilation(junction, structure=np.ones((3, 3)))
    lab, n = ndi.label(cut, structure=np.ones((3, 3)))
    out, used = [], 0
    for sl, i in zip(ndi.find_objects(lab), range(1, n + 1)):
        ys, xs = np.nonzero(lab[sl] == i)
        if len(ys) < MIN_LEN:
            continue
        path, closed = walk(list(zip((ys + sl[0].start).tolist(), (xs + sl[1].start).tolist())))
        k, arc = kind_of(path, closed)
        if not k or arc < MIN_LEN or (k == "flat straight" and arc > LONG_FLAT) or (k == "minim" and arc > LONG_UPRIGHT):
            continue
        out.append((k, arc, path))
        used += len(path)
    return out, p, g, used / max(1, int(sk.sum()))


def voynich_crops(np, Image, every):
    """Gray crops of Voynich working pages, the ink outside the traced line boxes whited out; one page in every
    `every` of each Currier language, in book order."""
    files = {r["folio"]: r["file"] for r in grid.read_tsv(PAGES)}
    meta = {r["page"]: r for r in grid.read_tsv(grid.HOLDOUT)}
    boxes = {}
    for r in grid.read_tsv(LINES):
        boxes.setdefault(r["image"], []).append(tuple(int(r[k]) for k in ("x0", "y0", "x1", "y1")))
    seen = {"A": 0, "B": 0}
    for page in boxes:
        m = meta.get(page)
        if not m or m["set"] != "development" or m.get("currier") not in seen or page not in files:
            continue
        seen[m["currier"]] += 1
        if (seen[m["currier"]] - 1) % every:
            continue
        im = np.asarray(Image.open(ROOT / files[page]).convert("L"), dtype=float) / 255
        bx = boxes[page]
        x0, y0 = min(b[0] for b in bx), min(b[1] for b in bx)
        x1, y1 = max(b[2] for b in bx), max(b[3] for b in bx)
        keep = np.zeros_like(im, dtype=bool)
        for a, b, c, d in bx:
            keep[b:d, a:c] = True
        crop = np.where(keep, im, np.median(im[keep]))[y0:y1, x0:x1]
        yield page, f"Voynich, Currier {m['currier']}", crop


def erbario_crops(np, Image):
    for folio, f, (x0, y0, x1, y1) in ERBARIO_BLOCKS:
        im = np.asarray(Image.open(ROOT / f).convert("L"), dtype=float) / 255
        yield folio, "Erbario (1400s humanistic cursive)", im[y0:y1, x0:x1]


COLORS = {"c-curve": (230, 120, 20), "reversed curve": (150, 80, 200), "arch": (40, 150, 70), "cup": (20, 150, 160),
          "loop": (220, 60, 130), "minim": (40, 90, 220), "flat straight": (120, 120, 120)}
PICTURES = [("strokes-voynich.png", "f103v", 0, 4), ("strokes-erbario.png", "76v", None, None),
            ("strokes-gothic.png", "kbt-y012 84v", "hand", None)]


def write_pictures():
    """Two crops with every measured stroke drawn in its kind's colour, for the page: four lines of f103v and the
    top of the Erbario's 76v block."""
    import numpy as np
    from PIL import Image
    from scipy import ndimage as ndi
    from skimage import filters, morphology as morph, transform
    files = {r["folio"]: r["file"] for r in grid.read_tsv(PAGES)}
    for name, page, first, n in PICTURES:
        if first == "hand":
            crop = next(c for nm, _g, c in hand_crops(np, Image, ink_mask) if nm == page)
            crop = crop[:int(crop.shape[0] * 0.1), :int(crop.shape[1] * 0.5)]
        elif first is None:
            folio, f, (x0, y0, x1, y1) = next(b for b in ERBARIO_BLOCKS if b[0] == page)
            im = np.asarray(Image.open(ROOT / f).convert("L"), dtype=float) / 255
            crop = im[y0:y0 + 190, x0:x1]
        else:
            bx = [tuple(int(r[k]) for k in ("x0", "y0", "x1", "y1")) for r in grid.read_tsv(LINES) if r["image"] == page]
            bx = bx[first:first + n]
            im = np.asarray(Image.open(ROOT / files[page]).convert("L"), dtype=float) / 255
            crop = im[min(b[1] for b in bx):max(b[3] for b in bx), min(b[0] for b in bx):max(b[2] for b in bx)]
        st, w, g, _cov = strokes_of(crop, np, ndi, filters, morph, transform)
        base = (0.55 + 0.45 * np.clip(g, 0, 1)) * 255
        rgb = np.stack([base] * 3, -1)
        for k, _L, path in st:
            lay = np.zeros(g.shape, bool)
            ys, xs = zip(*path)
            lay[list(ys), list(xs)] = True
            lay = ndi.binary_dilation(lay, iterations=1)
            rgb[lay] = COLORS[k]
        out = Image.fromarray(rgb.astype("uint8"))
        if out.width > 1400:
            out = out.resize((1400, round(out.height * 1400 / out.width)), Image.LANCZOS)
        out.save(WEB.parent / "data" / name, optimize=True)
        print(name, out.size)


def write_ink(every=6, ratios=(3.0, 4.0, 5.0)):
    import numpy as np
    from PIL import Image
    from scipy import ndimage as ndi
    from skimage import filters, morphology as morph, transform
    rows = []
    for src in (erbario_crops(np, Image), hand_crops(np, Image, ink_mask), voynich_crops(np, Image, every)):
        for page, group, crop in src:
            for ratio in ratios:
                st, xh, _g, cov = strokes_of(crop, np, ndi, filters, morph, transform, ratio)
                tot = sum(L for _, L, _p in st) or 1
                row = {"group": group, "page": page, "pitch_per_xh": f"{ratio:g}", "xheight_px": f"{xh:.1f}" if xh else "",
                       "coverage": f"{cov:.3f}", "strokes": len(st), "length": f"{tot:.0f}"}
                for k in INK_KINDS:
                    row[k] = f"{sum(L for kk, L, _p in st if kk == k) / tot:.4f}"
                rows.append(row)
                print(row, flush=True)
    write_tsv(OUT / "ink.tsv", rows, f"# written by tools/strokes.py --ink; shares of stroke length; the x-height taken as the line "
              f"pitch over pitch_per_xh and scaled to {XH} px; strokes under {MIN_LEN} px and flat straights over {LONG_FLAT} px "
              f"left out; coverage is the share of the skeleton measured; Voynich one working page in {every} of each Currier "
              f"language, inside its traced line boxes")


# --- shared -----------------------------------------------------------------------------------------------

def write_tsv(path, rows, header):
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(header + "\n")
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


MIN_STROKES = 150  # a crop with fewer measured strokes is a failed measurement (its line pitch was not found), left out


def group_means(rows, ratio="4"):
    """Length-weighted shares per group at one pitch-to-x-height ratio, with each page's row kept."""
    out = {}
    for r in rows:
        if r.get("pitch_per_xh", ratio) != ratio or int(r["strokes"]) < MIN_STROKES:
            continue
        g = out.setdefault(r["group"], {"pages": 0, "length": 0.0, **{k: 0.0 for k in INK_KINDS}, "per_page": []})
        L = float(r["length"])
        g["pages"] += 1
        g["length"] += L
        for k in INK_KINDS:
            g[k] += float(r[k]) * L
        g["per_page"].append(r)
    for g in out.values():
        for k in INK_KINDS:
            g[k] /= g["length"]
    return out


def self_test():
    fails = []
    if class_counts("chedy", VOYNICH_START) != {"c-curve": 5, "i-stroke": 0, "tall": 0, "other": 0}:
        fails.append("chedy is five c-curve letters")
    if class_counts("qokaiin", VOYNICH_START)["tall"] != 1 or class_counts("qokaiin", VOYNICH_START)["i-stroke"] != 4:
        fails.append("qokaiin: one gallows, four i-stroke letters (q, i, i, n)")
    if class_counts("minimum", LATIN_START) != {"c-curve": 0, "i-stroke": 7, "tall": 0, "other": 0}:
        fails.append("minimum is all minims")
    up = [(y, 5) for y in range(20)]
    if kind_of(up, False)[0] != "minim":
        fails.append("an upright line is a minim")
    flat = [(5, x) for x in range(20)]
    if kind_of(flat, False)[0] != "flat straight":
        fails.append("a level line is a flat straight")
    c = [(round(10 - 10 * math.cos(t / 10)), round(10 - 8 * math.sin(t / 10))) for t in range(0, 32)]
    if kind_of(c, False)[0] != "c-curve":
        fails.append(f"a bowl open to the right is a c-curve, got {kind_of(c, False)[0]}")
    rc = [(y, 20 - x) for y, x in c]
    if kind_of(rc, False)[0] != "reversed curve":
        fails.append("a bowl open to the left is a reversed curve")
    arch = [(round(10 - 8 * math.sin(t / 10)), round(10 - 10 * math.cos(t / 10))) for t in range(0, 32)]
    if kind_of(arch, False)[0] != "arch":
        fails.append(f"a hump is an arch, got {kind_of(arch, False)[0]}")
    if abs(pearson({"a": 3, "b": 1, "c": 0}, {"a": 6, "b": 2, "c": 0}) - 1) > 1e-9:
        fails.append("the same profile has r = 1")
    for f in fails:
        print("FAIL", f)
    print(f"strokes self-test: {len(fails)} failures")
    return 1 if fails else 0


def pct(x):
    return f"{100 * float(x):.0f}%"


def js_distance(p, q):
    """Jensen-Shannon distance (base 2) between two stroke mixes, 0 the same, 1 nothing shared."""
    m = [(a + b) / 2 for a, b in zip(p, q)]

    def kl(x, y):
        return sum(a * math.log2(a / b) for a, b in zip(x, y) if a > 0)
    return math.sqrt(max(0.0, (kl(p, m) + kl(q, m)) / 2))


# what the page calls each text and each stroke shape
PLAIN_TEXT = {
    "Voynich, all working pages": "The Voynich", "Voynich, Currier A": "The Voynich, pages written the first way", "Voynich, Currier B": "The Voynich, pages written the second way",
    "Erbario, as written (Italian and Latin, 1400s)": "Erbario, an Italian plant book",
    "Alchemical herbal (Latin)": "A plant book in Latin", "Macer, De viribus herbarum (Latin)": "Macer, a Latin poem about herbs",
    "LVII Ricette (Italian)": "57 recipes in Italian"}
PLAIN_KIND = {"c-curve": "like a c", "reversed curve": "like a backward c", "minim": "upright line", "flat straight": "flat line"}
ERBARIO_GROUP = "Erbario (1400s humanistic cursive)"



def a_or_ee():
    """Jacques Guy's claim of 2003, from meaning/a-or-ee.tsv (tools/a-or-ee.py): what follows a and what follows ee."""
    q = [r for r in csv.DictReader((l for l in open(ROOT / "meaning/a-or-ee.tsv", encoding="utf-8") if l[0] != "#"), delimiter="\t") if r["typed copy"] == "first" and r["pages"] == "second way"]
    s = {r["letter or stroke that comes next"]: r for r in q if r["what"] == "stroke"}
    ta, te = sum(int(r["after a"]) for r in s.values()), sum(int(r["after ee"]) for r in s.values())
    say = lambda n, of: "fewer than 1 in 100" if n / of < .005 else f"{100 * n / of:.0f} in 100"
    pairs = next(r for r in q if r["what"].startswith("pairs"))["letter or stroke that comes next"]
    n, w1, c1, w2, c2 = re.match(r"(\d+) pairs; the commonest: (\w+) (\d+) and (\w+) (\d+)", pairs).groups()
    row = lambda name, k: f"<tr><td>{name}</td><td>{say(int(s[k]['after a']), ta)}</td><td>{say(int(s[k]['after ee']), te)}</td></tr>"
    return f"""  <p id="a-or-ee">On the old mailing list in February 2003, Jacques Guy <a href="https://web.archive.org/web/20040319184648/http://www.voynich.net/Arch/2003/02/msg00278.html">made a guess</a>. Jacques thought <i>a</i> and <i>ee</i> are the same letter, and the scribe wrote whichever shape fit the first stroke of the next letter. So I counted which letters come after each one:</p>
  <table>
    <thead><tr><th>The next letter starts with</th><th>How often after <i>a</i></th><th>How often after <i>ee</i></th></tr></thead>
    <tbody>{row("A short line like an i", "i-stroke")}{row("A curve like a c", "c-curve")}{row("A tall line", "tall")}</tbody>
  </table>
  <p>So <i>a</i> almost always comes before a letter that starts with a short line, and <i>ee</i> almost always comes before a letter that starts with a curve. That count is from the pages written the second way. The Voynich is spelled two ways, and the pages written the first way come out about the same.</p>
  <p>I also looked for pairs of words that are the same except one has <i>a</i> where the other has <i>ee</i>. I found only {n}. In almost all of them, one of the two words is in the book a single time, like <i>{w1}</i> {c1} times and <i>{w2}</i> {"once" if c2 == "1" else c2 + " times"}. So I never see <i>a</i> and <i>ee</i> doing different jobs in the same spot. That’s what one letter with two shapes would look like. It doesn’t prove Jacques was right, because two different letters that each go with different neighbors would give the same counts. <a href="evidence.html#a-or-ee">See every count</a>.</p>
"""


def write_page():
    """web/site/strokes.html from strokes/letters.tsv, strokes/ink.tsv, strokes/gallows.tsv and sources/hands/hands.tsv;
    every number on the page is read from those tables here."""
    import html
    import importlib.util
    letters = grid.read_tsv(OUT / "letters.tsv")
    ink = grid.read_tsv(OUT / "ink.tsv")
    gal = grid.read_tsv(OUT / "gallows.tsv")
    hands = grid.read_tsv(HANDS_TSV)
    L = {r["text"]: r for r in letters}
    vall = L["Voynich, all working pages"]
    old = [r for r in letters if not r["text"].startswith("Voynich")]
    lo_c, hi_c = min(float(r["c-curve"]) for r in old), max(float(r["c-curve"]) for r in old)
    means = {ratio: group_means(ink, ratio) for ratio in ("3", "4", "5")}
    m4 = means["4"]
    A, B = m4["Voynich, Currier A"], m4["Voynich, Currier B"]

    def vec(v):
        return [v[k] for k in INK_KINDS]

    # the comparison hands: the Erbario and each Gothic manuscript, in date order
    info = {ERBARIO_GROUP: {"name": "Penn, LJS 419 (Erbario)", "date": "1400s", "place": "northern Italy",
                            "script": "humanistic cursive", "link": "https://openn.library.upenn.edu/Data/0001/html/ljs419.html"}}
    for r in hands:
        g = f"{r['shelfmark']} ({r['date']}, {r['script']})"
        site, _, rest = r["manuscript"].partition("-")
        info[g] = {"name": r["shelfmark"], "date": r["date"], "place": r["place"], "script": r["script"],
                   "link": f"https://www.e-codices.unifr.ch/en/list/one/{site}/{rest}"}

    def year(g):
        return int(re.search(r"\d{4}", info[g]["date"]).group(0)) if re.search(r"\d{4}", info[g]["date"]) else 1450
    others = sorted((g for g in m4 if g in info), key=year)

    def nearest(m, cur):
        d = sorted((js_distance(vec(m[cur]), vec(m[g])), g) for g in others)
        return d

    def pct1(x):
        return f"{100 * x:.0f}%"

    def rng(v, k):
        xs = sorted(float(r[k]) for r in v["per_page"])
        return f"{pct1(xs[0])}–{pct1(xs[-1])}"

    def r_of(cur, pages, pair):
        return next(float(r["r"]) for r in gal if r["currier"] == cur and r["pages"] == pages and r["pair"] == pair)

    letter_rows = "".join(
        f"<tr><td>{html.escape(PLAIN_TEXT.get(r['text'], r['text']))}</td><td>{int(r['letters']):,}</td><td>{pct(r['c-curve'])}</td>"
        f"<td>{pct(r['i-stroke'])}</td><td>{pct(r['tall'])}</td></tr>" for r in letters)
    dA = dict((g, d) for d, g in nearest(m4, "Voynich, Currier A"))
    dB = dict((g, d) for d, g in nearest(m4, "Voynich, Currier B"))
    ink_rows = ""
    for g in others:
        i, v = info[g], m4[g]
        ink_rows += (f"<tr><td><a href=\"{i['link']}\">{html.escape(i['name'])}</a><br><span class=r>{html.escape(i['date'])}"
                     f"{', ' + html.escape(i['place']) if i['place'] else ''}</span></td><td>{v['pages']}</td>"
                     f"<td>{pct1(v['c-curve'])} <span class=r>({rng(v, 'c-curve')})</span></td>"
                     f"<td>{pct1(v['minim'])} <span class=r>({rng(v, 'minim')})</span></td>"
                     f"<td>{dA[g]:.2f}</td><td>{dB[g]:.2f}</td></tr>")
    for name, v in (("The Voynich, pages written the first way", A), ("The Voynich, pages written the second way", B)):
        ink_rows += (f"<tr><td><b>{name}</b></td><td>{v['pages']}</td><td>{pct1(v['c-curve'])} <span class=r>({rng(v, 'c-curve')})</span></td>"
                     f"<td>{pct1(v['minim'])} <span class=r>({rng(v, 'minim')})</span></td><td></td><td></td></tr>")
    gc = [m4[g]["c-curve"] for g in others]
    gm = [m4[g]["minim"] for g in others]
    firsts = set()
    for ratio in ("3", "4", "5"):
        m = means[ratio]
        na, nb = nearest(m, "Voynich, Currier A"), nearest(m, "Voynich, Currier B")
        firsts |= {na[0][1], nb[0][1]}
    top = next(iter(firsts)) if len(firsts) == 1 else None
    second = nearest(m4, "Voynich, Currier B")[1][1]
    gal_rows = ""
    for pair, note in (("k~t", ""), ("p~f", ""), ("k~f", "look alike"), ("t~p", "look alike")):
        gal_rows += (f"<tr><td><b>{pair.replace('~', ' and ')}</b> <span class=r>{note}</span></td><td>{r_of('all', 'even', pair):.2f}</td>"
                     f"<td>{r_of('all', 'odd', pair):.2f}</td><td>{r_of('A', 'both', pair):.2f}</td><td>{r_of('B', 'both', pair):.2f}</td></tr>")

    def nxt(cur, g):
        return next(r["r"] for r in gal if r["currier"] == cur and r["pages"] == "both" and r["pair"] == f"{g} then")
    e_after = {g: dict(x.split(":") for x in nxt("all", g).split()).get("e", "0") for g in GALLOWS}
    legend = "".join(f'<span class="key"><i style="background:rgb{COLORS[k]}"></i>{PLAIN_KIND.get(k, k)}</span>' for k in INK_KINDS)
    spec = importlib.util.spec_from_file_location("site_nav", ROOT / "tools" / "site-nav.py")
    site_nav = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(site_nav)
    nav = site_nav.nav("strokes.html")
    nearest_line = (f"The closest is <a href=\"{info[top]['link']}\">a book from {html.escape(info[top]['date'])}</a> now in {html.escape(info[top]['name'].split(',')[0])}. "
                    f"Next is one from {html.escape(info[second]['date'])} in {html.escape(info[second]['name'].split(',')[0])}. I tried three letter sizes, and the same book came first each time."
                    if top else "Which book is closest changes with the letter size, so none stands out.")
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pen strokes</title>
<meta name="description" content="Are Voynich letters just c’s and i’s with extra bits? How they compare with real handwriting from the 1300s and 1400s.">
<link rel="stylesheet" href="style.css">
<style>
  #ps{{max-width:960px;margin:0 auto;padding:8px 16px 40px}}
  #ps .lead{{color:var(--muted);font-size:15px;margin:10px 0 4px;max-width:760px}}#ps .lead b{{color:var(--text)}}
  #ps h2{{font-size:17px;margin:26px 0 8px;color:var(--text)}}
  #ps p,#ps li{{color:var(--muted);font-size:14px;line-height:1.5;max-width:760px}}
  #ps p a,#ps li a,#ps td a{{color:var(--accent)}}
  #ps table{{width:100%;border-collapse:collapse;font-size:13px;margin-top:6px}}
  #ps th,#ps td{{text-align:left;padding:7px 6px;border-bottom:1px solid #353a43;vertical-align:top;color:var(--muted)}}
  #ps th{{color:var(--text);font-weight:600}}
  #ps .r{{color:#8b919c;font-size:12px}}
  #ps figure{{margin:12px 0}}#ps figure img{{width:100%;border-radius:8px;display:block}}
  #ps figcaption{{color:var(--muted);font-size:12px;margin-top:4px}}
  #ps .keys{{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:12px;color:var(--muted);margin:6px 0}}
  #ps .key i{{display:inline-block;width:14px;height:4px;border-radius:2px;margin-right:5px;vertical-align:middle}}
  @media (max-width:640px){{#ps .hide-phone{{display:none}}#ps table{{display:block;overflow-x:auto}}}}
</style>
</head>
<body>
<header>
  <h1><a href="research.html">Voynich research</a></h1>
  {nav}
</header>
<main id="ps">
  <p class="lead"><b>How would you start a Voynich letter?</b> Draw a little curve like a c and you’ve got the first stroke of about {pct(vall['c-curve'])} of the letters. A short line like an i gets you another {pct(vall['i-stroke'])}. In the Latin and Italian I checked, only {pct(lo_c)} to {pct(hi_c)} start with that curve. The pen moves much the way other pens did in the 1300s and 1400s. What’s odd is how often the scribes picked the same few strokes.</p>
  <p>Someone on Reddit asked in November 2026 if the letters were mostly c’s and i’s with extra bits. Prescott Currier noticed the pattern in 1976. Brian Cham built a whole system around it in 2014. I wanted to see how often other scribes did the same thing.</p>
{a_or_ee()}
  <h2>How each letter starts</h2>
  <p>I sorted every letter by the first line the pen makes. It’s a curve like a c, a short line like an i, or a tall line like an l. Then I did the same with four Latin and Italian texts about plants and recipes.</p>
  <table>
    <thead><tr><th>Text</th><th>Letters</th><th>Like a c</th><th>Like an i</th><th>Tall</th></tr></thead>
    <tbody>{letter_rows}</tbody>
  </table>
  <p>The Voynich has about {float(vall['c-curve']) / float(vall['i-stroke']):.0f} letters that start like a c for every one that starts like an i. In the other texts it’s closer to even. They also have more tall letters.</p>
  <p>The Voynich is spelled two ways, and each page uses one or the other. I call them the first way and the second way. On this count they come out almost the same.</p>

  <h2>How the pen moves</h2>
  <p>Next I looked at the ink in the photos. A program traced every line, cut it where lines cross or join, and sorted the pieces by shape. I ran it on the Voynich and on six other handwritten books, from about 1350 to 1454. Each color below is a different shape.</p>
  <div class="keys">{legend}</div>
  <figure><img src="data/strokes-voynich.png" alt="Four lines of the Voynich with each pen stroke colored by its shape" loading="lazy"><figcaption>The Voynich, page 103v.</figcaption></figure>
  <figure><img src="data/strokes-gothic.png" alt="Lines from a book of 1407 with each pen stroke colored by its shape" loading="lazy"><figcaption>A book from 1407, now in Frauenfeld, Switzerland (Y 12, page 84v). The pen was thick, so the program missed more of it.</figcaption></figure>
  <figure><img src="data/strokes-erbario.png" alt="Four lines of the Erbario with each pen stroke colored by its shape" loading="lazy"><figcaption>The <i>Erbario</i>, an Italian plant book from the 1400s (page 76v).</figcaption></figure>
  <table>
    <thead><tr><th>Book</th><th>Pages I measured</th><th>Curves like a c</th><th>Upright lines</th><th>How far from the Voynich pages written the first way</th><th>How far from the pages written the second way</th></tr></thead>
    <tbody>{ink_rows}</tbody>
  </table>
  <p>The small numbers are the lowest and highest page. In the last two columns, 0 means the same mix of shapes, so lower is closer.</p>
  <p>The Voynich lands in the middle of the other books. {nearest_line} <a href="evidence.html#ink-strokes">See every page I measured</a>.</p>
  <p>The two closest books come from around Lake Constance, where Switzerland, Germany and Austria meet. They’re about as old as the Voynich’s pages, which were made between 1404 and 1438. That doesn’t mean the Voynich is from there. I only measured two pages from each of those books.</p>

  <h2>The four tall letters</h2>
  <p>The Voynich has four tall letters. People type them as k, t, p and f. The person on Reddit thought k goes with f, and t goes with p, because they look alike. So I checked which letters come after each one. A 1 means two letters are always followed by the same things. <a href="evidence.html#tall-letters">See every pair</a>.</p>
  <table>
    <thead><tr><th>Pair</th><th>Half the pages</th><th>The other half</th><th>Pages written the first way</th><th>Pages written the second way</th></tr></thead>
    <tbody>{gal_rows}</tbody>
  </table>
  <p>The numbers say the opposite. k is followed by the same letters as t, and p is followed by the same letters as f. The letter typed as e comes after k {pct(e_after['k'])} of the time and after t {pct(e_after['t'])} of the time. It never comes after p or f, which Currier noticed too. The pairing from Reddit only works for t and p, and only on the pages written the first way.</p>

  <h2>So what does that tell you?</h2>
  <ul>
    <li>Whoever wrote the Voynich used a pen like other people did at the time.</li>
    <li>The letters can’t be Latin or Italian with each letter swapped for a new one that starts the same way. The mix is too different.</li>
    <li>It doesn’t tell you what the Voynich says.</li>
  </ul>
  <p class="r">I measured this on November 23, 2026. I left out the 40 pages I’m saving for one last check.</p>
<p class="all-data">Download everything behind this page: <a href="data/tests/strokes.tsv" download>strokes.tsv</a>, <a href="data/tests/ink-strokes.tsv" download>ink-strokes.tsv</a>, <a href="data/tests/tall-letters.tsv" download>tall-letters.tsv</a>. Or <a href="evidence.html">see every test</a>.</p>
</main>
</body>
</html>
"""
    if WEB.exists():  # the head and menu on the page are kept; only the words and tables are written again
        live = WEB.read_text(encoding="utf-8")
        part = re.compile(r'<main id="ps">.*?</main>', re.S)
        desc = re.compile(r'<meta name="description"[^>]*>')
        new, words = part.search(page).group(0), desc.search(page).group(0)
        page = desc.sub(lambda m: words, part.sub(lambda m: new, live, count=1), count=1)
    WEB.write_text(page, encoding="utf-8")
    print("wrote", WEB)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--letters", action="store_true")
    ap.add_argument("--gallows", action="store_true")
    ap.add_argument("--ink", action="store_true")
    ap.add_argument("--every", type=int, default=6)
    ap.add_argument("--fetch-hands", action="store_true")
    ap.add_argument("--pictures", action="store_true")
    ap.add_argument("--web", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.letters:
        write_letters()
    if a.gallows:
        write_gallows()
    if a.ink:
        write_ink(a.every)
    if a.fetch_hands:
        fetch_hands()
    if a.pictures:
        write_pictures()
    if a.web:
        write_page()
    return 0


if __name__ == "__main__":
    sys.exit(main())
