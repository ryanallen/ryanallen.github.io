"""The Voynich labels and what each one stands beside: the anchor words.

    python -I voynich/tools/anchors.py --labels                 # write anchors.tsv: every label locus, placed, matched by place
    python -I voynich/tools/anchors.py --sheet OUT.jpg PAGE     # a page's labels and what each is matched to, for checking by eye
    python -I voynich/tools/anchors.py --check                  # hold anchors.tsv and specimens.tsv to the text and the boxes
    python -I voynich/tools/anchors.py --self-test

A label is a locus whose Zandbergen-Landini unit starts with L. Each is placed on its page, by the first of:
  boxes         its word boxes in glyphs/boxes.tsv (our own);
  pangolinforge PangolinForge's Yale-registered word box whose EVA matches the label's first word, taken in page order
                (sources/pangolinforge/; their boxes share our Yale images' pixels);
  circle        on the Rosettes, the circle ZL's comment names ({circle:locus}), its drawing from drawings.tsv;
  hand          anchors-hand.tsv, placed by hand on a gridded sheet;
and is otherwise left unplaced, so it is never counted as matched.

Every box here is in the page's sheet frame (its own panel, scaled to 1500 px high), as drawings.tsv and plants.tsv
have theirs. A placed label is matched to the smallest drawing, plant or specimen whose box holds its middle, or else
the nearest within NEAR px; anchors-fixes.tsv overrides a match found wrong on the sheets, with its reason.
"""

import argparse
import csv
import difflib
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import drawings as dr  # noqa: E402

ROOT = dr.ROOT
ANCHORS = ROOT / "anchors" / "anchors.tsv"
HAND = ROOT / "anchors" / "anchors-hand.tsv"
FIXES = ROOT / "anchors" / "anchors-fixes.tsv"
SPECIMENS = ROOT / "anchors" / "specimens.tsv"
PLANTS = ROOT / "plants" / "plants.tsv"
HOLDOUT = ROOT / "pages" / "holdout.tsv"
PF = ROOT / "sources" / "pangolinforge" / "registered_word_boxes_v3.csv"
NEAR = 120
COLS = ["locus", "page", "eva", "unit", "set", "placed_by", "box", "thing", "thing_kind", "named", "verdict", "gap", "matched_by"]
# The Rosettes' nine circles as ZL numbers them (1 4 7 / 2 5 8 / 3 6 9 down the columns) to drawings.tsv's rows a to i.
ROS_CIRCLE = {"1": "fRos.a", "4": "fRos.b", "7": "fRos.c", "2": "fRos.d", "5": "fRos.e", "8": "fRos.f",
              "3": "fRos.g", "6": "fRos.h", "9": "fRos.i"}


def labels(lines):
    """Every label locus in book order of its file, with its words."""
    out = []
    for loc, (unit, words) in lines.items():
        if unit.startswith("L"):
            out.append((loc, unit, words))
    return out


def ros_circles():
    """fRos label locus -> its circle, from ZL's {circle:locus} comment, or the circle its section opens with."""
    out, cur = {}, None
    for l in (ROOT / "text" / "fRos.txt").read_text(encoding="utf-8").splitlines():
        m = re.search(r"Start of circle (\d)", l)
        if m:
            cur = m.group(1)
        m = re.match(r"<(fRos\.\d+),([^>]*)>\s*(.*)", l)
        if m:
            c = re.search(r"<!(\d):\d+>", m.group(3))
            if c:
                cur = c.group(1)
            out[m.group(1)] = cur
    return out


def sheet_box(box, panel, h):
    """A full-image box to the page's sheet frame."""
    a = dr.to_sheet(box[0], box[1], panel, h)
    b = dr.to_sheet(box[2], box[3], panel, h)
    return [round(a[0]), round(a[1]), round(b[0]), round(b[1])]


def union(bs):
    return [min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)]


def pf_failed(page, _cache={}):
    if not _cache:
        with open(PF.parent / "fit_summary.csv", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                _cache[r["folio"]] = r.get("status", "")
    return _cache.get(page) == "FAIL"


def pf_words():
    out = {}
    if not PF.exists():
        return out
    with open(PF, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["flag"]:
                continue
            out.setdefault(r["folio"], []).append(
                (int(r["word_index"]), r["eva_audit_only"],
                 [float(r["registered_x0"]), float(r["registered_y0"]), float(r["registered_x1"]), float(r["registered_y1"])]))
    for v in out.values():
        v.sort()
    return out


def refit(words, ours):
    """A scale and shift per axis taking PangolinForge's boxes onto ours, fitted by least squares on the middles of the
    words both have with the same EVA (each reading unique on the page in both); None with fewer than 8 such words.
    Their own fit failed on some pages (f102v2), and this lays their words back on ours."""
    from collections import Counter
    cp = Counter(e for i, e, b in words)
    co = Counter(e for e, b in ours)
    mo = {e: b for e, b in ours if co[e] == 1}
    pairs = [(b, mo[e]) for i, e, b in words if cp[e] == 1 and e in mo and len(e) >= 4]
    if len(pairs) < 8:
        return None

    def solve(pairs):
        fit = []
        for k in (0, 1):
            xs = [(p[k] + p[k + 2]) / 2 for p, q in pairs]
            ys = [(q[k] + q[k + 2]) / 2 for p, q in pairs]
            n = len(xs)
            mx, my = sum(xs) / n, sum(ys) / n
            vx = sum((x - mx) ** 2 for x in xs)
            a = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / vx if vx else 1
            fit.append((a, my - a * mx))
        (ax, bx), (ay, by) = fit
        res = [abs(((p[0] + p[2]) / 2) * ax + bx - (q[0] + q[2]) / 2) + abs(((p[1] + p[3]) / 2) * ay + by - (q[1] + q[3]) / 2)
               for p, q in pairs]
        return ax, bx, ay, by, res

    # drop the worst word while it lies far off the rest (a reading shared by chance, not the same word), then fit again
    keep = list(pairs)
    *f, res = solve(keep)
    while len(keep) > 8 and max(res) > max(3 * sorted(res)[len(res) // 2], 30):
        keep.pop(res.index(max(res)))
        *f, res = solve(keep)
    return (*f, len(keep), sorted(res)[len(res) // 2])


def apply_fit(box, f):
    ax, bx, ay, by = f[:4]
    return [box[0] * ax + bx, box[1] * ay + by, box[2] * ax + bx, box[3] * ay + by]


def pf_place(page_labels, words, used):
    """Each label's PangolinForge box: the word reading most like its first word (ratio 0.6 or more, 0.75 for a word
    of four letters or fewer), not yet used,
    the nearest in page order after the last one taken breaking ties. -> {locus: (box, ratio)}"""
    out, last = {}, -1
    for loc, first in page_labels:
        best = None
        for i, eva, box in words:
            if i in used:
                continue
            r = difflib.SequenceMatcher(None, first, eva).ratio()
            if r < (0.75 if len(first) <= 4 else 0.6):
                continue
            key = (-round(r, 3), (i - last) % 100000)
            if best is None or key < best[0]:
                best = (key, i, box, r)
        if best:
            used.add(best[1])
            last = best[1]
            out[loc] = (best[2], best[3])
    return out


def on_any(box, taken):
    """Whether a box's middle lies inside any of our boxed words: a PangolinForge word there is a paragraph word."""
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    return any(t[0] <= cx <= t[2] and t[1] <= cy <= t[3] for t in taken)


def things(page, rows, plants, specimens):
    """What a label can stand beside on its page: [(id, kind, named, verdict, box)], a whole-page drawing left out."""
    out = []
    for r in rows:
        if r["page"] == page and r["kind"] != "none" and r["box"]:
            out.append((r["id"], r["kind"], r["named"], r["verdict"], [int(v) for v in r["box"].split(",")]))
    for p in plants:
        if p["page"] == page and p["box"]:
            out.append((p["id"], "plant", p["plant"], p["verdict"], [int(v) for v in p["box"].split(",")]))
    for s in specimens:
        if s["page"] == page:
            out.append((s["id"], "specimen", s.get("named", ""), "", [int(v) for v in s["box"].split(",")]))
    return out


def gap(a, b):
    dx = max(b[0] - a[2], a[0] - b[2], 0)
    dy = max(b[1] - a[3], a[1] - b[3], 0)
    return (dx * dx + dy * dy) ** 0.5


def match(box, cands, page_area=None):
    """The smallest thing whose box holds the label's middle, or the nearest within NEAR; a thing covering most
    of its page (a whole foldout's frame) only where nothing smaller fits. -> (thing, gap) or (None, None)"""
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    area = lambda t: (t[4][2] - t[4][0]) * (t[4][3] - t[4][1])
    inside = [t for t in cands if t[4][0] <= cx <= t[4][2] and t[4][1] <= cy <= t[4][3]]
    small = [t for t in inside if not page_area or area(t) < 0.85 * page_area]
    if small:
        return min(small, key=area), 0
    near = sorted(((gap(box, t[4]), area(t), t) for t in cands if not page_area or area(t) < 0.85 * page_area),
                  key=lambda x: (x[0], x[1]))
    if near and near[0][0] <= NEAR:
        return near[0][2], round(near[0][0])
    if inside:
        return min(inside, key=area), 0
    return None, None


def holdout_sets():
    return {r["page"]: r["set"] for r in dr.read_tsv(HOLDOUT)}


def build_rows():
    lines = dr.text_lines()
    pages = dr.all_pages()
    panels = dr.read_panels()
    boxes = dr.read_boxes()
    rows = dr.read_tsv(dr.DRAWINGS)
    plants = dr.read_tsv(PLANTS)
    specimens = dr.read_tsv(SPECIMENS)
    hand = {r["locus"]: [int(v) for v in r["box"].split(",")] for r in dr.read_tsv(HAND)}
    fixes = {r["locus"]: r for r in dr.read_tsv(FIXES)}
    sets = holdout_sets()
    circles = ros_circles()
    pfw = pf_words()
    spec_row = {x["id"]: x["row"] for x in specimens}
    by_locus = {}
    for bs in boxes.values():
        for b in bs:
            by_locus.setdefault(b["locus"], []).append([int(b[k]) for k in ("x0", "y0", "x1", "y1")])
    labs = labels(lines)
    placed = {}
    for loc, unit, words in labs:
        page = loc.split(".")[0]
        if page not in pages:
            continue
        img, f, w, h = pages[page]
        pan = panels.get((img, page), [0, 0])
        if loc in hand:
            placed[loc] = ("hand", hand[loc])
        elif loc in by_locus:
            placed[loc] = ("boxes", sheet_box(union(by_locus[loc]), pan, h))
    # PangolinForge, page by page, in locus order, its words already taken by our boxed loci left free (they are
    # other words); only labels not placed above.
    for page in sorted({l[0].split(".")[0] for l in labs}):
        todo = [(loc, words[0]) for loc, unit, words in labs if loc.split(".")[0] == page and loc not in placed and words]
        if not todo or page not in pfw or page not in pages:
            continue
        img, f, w, h = pages[page]
        pan = panels.get((img, page), [0, 0])
        taken = [[int(b[k]) for k in ("x0", "y0", "x1", "y1")] for b in boxes.get(page, [])
                 if not lines.get(b["locus"], ("", []))[0].startswith("L")]
        ours = [(re.sub(r"@\d+;", "", b["eva"]), [int(b[k]) for k in ("x0", "y0", "x1", "y1")]) for b in boxes.get(page, [])]
        f = refit(pfw[page], ours)
        if f and f[5] < 40:
            words = [(i, e, apply_fit(b, f)) for i, e, b in pfw[page]]
            tag = " refit"
        elif pf_failed(page):
            continue
        else:
            words, tag = pfw[page], ""
        free = [wd for wd in words if not on_any(wd[2], taken)]
        for loc, (box, r) in pf_place(todo, free, set()).items():
            placed[loc] = (f"pangolinforge {r:.2f}{tag}", sheet_box([round(v) for v in box], pan, h))
    out = []
    for loc, unit, words in labs:
        page = loc.split(".")[0]
        how, box = placed.get(loc, ("unplaced", None))
        thing = None
        g = None
        if page == "fRos" and loc not in placed and circles.get(loc) in ROS_CIRCLE:
            how = "circle " + circles[loc]
            t = [r for r in rows if r["id"] == ROS_CIRCLE[circles[loc]]][0]
            thing, g = (t["id"], t["kind"], t["named"], t["verdict"], None), 0
        elif box and page in pages:
            img, f, w, h = pages[page]
            W, H = dr.scaled(w, h)
            cands = things(page, rows, plants, specimens)
            thing, g = match(box, cands, W * H)
            if thing and thing[1] == "plant":
                inrow = [t for t in cands if t[1] == "specimen" and spec_row.get(t[0]) == thing[0]]
                sp = nearest_specimen(box, inrow) if inrow else None
                if sp:
                    thing, g = sp, round(gap(box, sp[4]))
        by = "place" if thing else ""
        if loc in fixes:
            fx = fixes[loc]
            cand = {t[0]: t for t in things(page, rows, plants, specimens)}
            thing = cand.get(fx["thing"]) if fx["thing"] else None
            g = "" if thing else None
            by = "fixed: " + fx["reason"]
        out.append({"locus": loc, "page": page, "eva": ".".join(words), "unit": unit, "set": sets.get(page, ""),
                    "placed_by": how, "box": ",".join(map(str, box)) if box else "",
                    "thing": thing[0] if thing else "", "thing_kind": thing[1] if thing else "",
                    "named": thing[2] if thing else "", "verdict": thing[3] if thing else "",
                    "gap": "" if g is None else str(g), "matched_by": by})
    return out


SPEC_COLS = ["id", "page", "row", "box", "found_by", "labels"]


END = 60   # an end strip reaches this far past its label, not to the row's edge, where the jars stand


def strips(row_box, labs):
    """A row's specimens as strips, one per label. A label in the row's upper half heads the strip below it, from its
    own top to the row's foot; one in the lower half stands under the strip above it, from the row's top to its own
    foot. Across, each strip runs halfway to the next label of its half, and at the ends END px past its label.
    -> [(locus, box)] upper half then lower, each left to right"""
    mid = (row_box[1] + row_box[3]) / 2
    out = []
    for half in ("top", "foot"):
        group = sorted([l for l in labs if ((l[1][1] + l[1][3]) / 2 < mid) == (half == "top")],
                       key=lambda l: (l[1][0] + l[1][2]) / 2)
        mids = [(l[1][0] + l[1][2]) / 2 for l in group]
        for i, (loc, b) in enumerate(group):
            x0 = max(row_box[0], b[0] - END) if i == 0 else round((mids[i - 1] + mids[i]) / 2)
            x1 = min(row_box[2], b[2] + END) if i == len(group) - 1 else round((mids[i] + mids[i + 1]) / 2)
            y0, y1 = (max(row_box[1], b[1]), row_box[3]) if half == "top" else (row_box[1], min(row_box[3], b[3]))
            out.append((loc, [x0, y0, x1, y1]))
    return out


def find_specimens(pages_list=None):
    """Each pharmaceutical row's specimens: those boxed by hand kept as they are; in every other row, one strip per
    label standing in the row (strips()), a label placed by hand only as a band (f101v) giving none. Written to specimens.tsv for checking on the sheets."""
    sets = {r["page"]: r for r in dr.read_tsv(HOLDOUT)}
    plants = dr.read_tsv(PLANTS)
    anchors = dr.read_tsv(ANCHORS)
    old = [s for s in dr.read_tsv(SPECIMENS) if s["found_by"] == "hand"]
    hand_rows = {s["row"] for s in old}
    out = list(old)
    for p in plants:
        if sets.get(p["page"], {}).get("section") != "P" or (pages_list and p["page"] not in pages_list):
            continue
        if p["id"] in hand_rows:
            continue
        rb = [int(v) for v in p["box"].split(",")]
        labs = []
        for a in anchors:
            if a["page"] != p["page"] or not a["box"] or a["matched_by"].startswith("fixed") or a["placed_by"] == "hand":
                continue
            b = [int(v) for v in a["box"].split(",")]
            cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            if rb[0] <= cx <= rb[2] and rb[1] <= cy <= rb[3]:
                labs.append((a["locus"], b))
        for k, (loc, b) in enumerate(strips(rb, labs), 1):
            out.append({"id": f"{p['id']}{k}", "page": p["page"], "row": p["id"], "box": ",".join(map(str, b)),
                        "found_by": "strip", "labels": ""})
    out.sort(key=lambda s: (s["row"], int(re.sub(r"\D", "", s["id"].split(".")[1]) or 0)))
    write_specimens(out)
    print(f"specimens.tsv: {len(out)} specimens in {len({s['row'] for s in out})} rows")
    return 0


def write_specimens(specs):
    with open(SPECIMENS, "w", encoding="utf-8", newline="") as f:
        f.write("# Each specimen drawn in a pharmaceutical row (plants.tsv holds the row), boxed in the page's sheet frame "
                "(1500 px high), for the-anchor-words; written by tools/anchors.py --specimens and checked on the sheets: "
                "found_by strip (the row under a label, halfway to the next label each side) or hand (boxed by hand on a "
                "gridded sheet, kept when the finder runs again); labels: the label loci anchors.tsv ties to it\n")
        f.write("\t".join(SPEC_COLS) + "\n")
        for s in specs:
            f.write("\t".join(s.get(c, "") for c in SPEC_COLS) + "\n")


def nearest_specimen(box, specs):
    """The specimen a label in a pharmaceutical row names: the nearest across, with any gap below or above added."""
    cx = (box[0] + box[2]) / 2
    best = None
    for s in specs:
        b = s[4]
        dx = 0 if b[0] <= cx <= b[2] else min(abs(cx - b[0]), abs(cx - b[2]))
        dy = max(b[1] - box[3], box[1] - b[3], 0)
        d = dx + 0.5 * dy
        if best is None or d < best[0]:
            best = (d, s)
    return best[1] if best and best[0] <= NEAR else None


def write_labels():
    out = build_rows()
    specs = dr.read_tsv(SPECIMENS)
    if specs:
        tied = {}
        for r in out:
            if r["thing_kind"] == "specimen":
                tied.setdefault(r["thing"], []).append(r["locus"])
        for s in specs:
            s["labels"] = ";".join(tied.get(s["id"], []))
        write_specimens(specs)
    with open(ANCHORS, "w", encoding="utf-8", newline="") as f:
        f.write("# Every Voynich label (a ZL locus whose unit starts with L) and what it stands beside, for the-anchor-words; "
                "written by tools/anchors.py --labels. placed_by: boxes (glyphs/boxes.tsv), pangolinforge RATIO (their "
                "registered word box, its EVA's likeness to the label's first word), circle N (the Rosettes circle ZL's "
                "comment names), hand (anchors-hand.tsv) or unplaced; box in the page's sheet frame (its panel at 1500 px "
                "high); thing: the drawing (drawings.tsv), plant (plants.tsv) or specimen (specimens.tsv) whose box holds "
                "the label or lies nearest within 120 px (gap), or none; matched_by: place, or fixed with the reason "
                "(anchors-fixes.tsv); set: development or final in holdout.tsv\n")
        f.write("\t".join(COLS) + "\n")
        for r in out:
            f.write("\t".join(r[c] for c in COLS) + "\n")
    n = len(out)
    placed = sum(r["placed_by"] != "unplaced" for r in out)
    matched = sum(bool(r["thing"]) for r in out)
    print(f"anchors.tsv: {n} labels, {placed} placed, {matched} matched")
    return 0


def kind_of(thing_kind):
    """Which list a thing comes from: drawings.tsv and plants.tsv letter their rows alike (f99r.a is a jar in one
    and a row of specimens in the other), so a thing is read with its kind."""
    return thing_kind if thing_kind in ("plant", "specimen") else "drawing"


def check_rows(rows, lines, ids, pages_wh):
    bad = []
    labs = {loc for loc, (u, w) in lines.items() if u.startswith("L")}
    have = {r["locus"] for r in rows}
    for loc in sorted(labs - have):
        bad.append(f"anchors: label {loc} has no row")
    for r in rows:
        if r["locus"] not in labs:
            bad.append(f"anchors: {r['locus']} is no label in the text")
        key = (kind_of(r["thing_kind"]), r["thing"])
        if r["thing"] and key not in ids:
            bad.append(f"anchors {r['locus']}: {r['thing']} is no {key[0]} in its list")
        elif r["thing"] and ids.get(key) != r["page"]:
            bad.append(f"anchors {r['locus']}: {r['thing']} is not on {r['page']}")
        if r["placed_by"] == "unplaced" and r["thing"] and not r["matched_by"].startswith("fixed"):
            bad.append(f"anchors {r['locus']}: matched but never placed")
        if r["box"]:
            b = [int(v) for v in r["box"].split(",")]
            W, H = pages_wh.get(r["page"], (0, 0))
            if not (b[0] < b[2] and b[1] < b[3] and -20 <= b[0] and b[2] <= W + 20 and -20 <= b[1] and b[3] <= H + 20):
                bad.append(f"anchors {r['locus']}: box {r['box']} off its page")
    return bad


def check_specimens(specs, plants):
    bad = []
    rows = {p["id"]: p for p in plants}
    seen = set()
    for s in specs:
        if s["id"] in seen:
            bad.append(f"specimens: {s['id']} twice")
        seen.add(s["id"])
        p = rows.get(s["row"])
        if not p:
            bad.append(f"specimens {s['id']}: row {s['row']} is not in plants.tsv")
            continue
        a = [int(v) for v in s["box"].split(",")]
        b = [int(v) for v in p["box"].split(",")]
        if not (a[0] >= b[0] - 10 and a[1] >= b[1] - 10 and a[2] <= b[2] + 10 and a[3] <= b[3] + 10):
            bad.append(f"specimens {s['id']}: box {s['box']} outside its row {s['row']} ({p['box']})")
    return bad


LATIN = ROOT / "anchors" / "latin-notes.tsv"
LATIN_COLS = ["page", "where", "kind", "hand", "text", "reading_here", "translation", "language", "uncertainty", "credit"]


def check_latin(rows, pages):
    """Every Latin-alphabet note on a page of the book, every field filled, every reading credited."""
    bad = []
    for r in rows:
        if r.get("page") not in pages:
            bad.append(f"latin-notes: {r.get('page')} is no page")
        for c in LATIN_COLS:
            if not (r.get(c) or "").strip():
                bad.append(f"latin-notes {r.get('page')} {r.get('where')}: no {c}")
    return bad


def run_check():
    lines = dr.text_lines()
    pages = dr.all_pages()
    rows = dr.read_tsv(ANCHORS)
    plants = dr.read_tsv(PLANTS)
    specs = dr.read_tsv(SPECIMENS)
    ids = {("drawing", r["id"]): r["page"] for r in dr.read_tsv(dr.DRAWINGS)}
    ids.update({("plant", p["id"]): p["page"] for p in plants})
    ids.update({("specimen", s["id"]): s["page"] for s in specs})
    wh = {p: dr.scaled(w, h) for p, (i, f, w, h) in pages.items()}
    bad = check_rows(rows, lines, ids, wh) + check_specimens(specs, plants) + check_latin(dr.read_tsv(LATIN), pages)
    for b in bad:
        print(b)
    print(f"anchors: {len(rows)} labels, {len(specs)} specimens, {len(bad)} faults")
    return 1 if bad else 0


def draw_sheet(out, page, width=1100):
    from PIL import ImageDraw
    pages = dr.all_pages()
    im = dr.page_image(page, pages)
    W, H = im.size
    rows = [r for r in dr.read_tsv(ANCHORS) if r["page"] == page]
    cands = {t[0]: t for t in things(page, dr.read_tsv(dr.DRAWINGS), dr.read_tsv(PLANTS), dr.read_tsv(SPECIMENS))}
    d = ImageDraw.Draw(im)
    for t in cands.values():
        d.rectangle(t[4], outline=(0, 120, 255), width=3)
        d.text((t[4][0] + 4, t[4][1] + 2), t[0].split(".", 1)[1], fill=(0, 80, 220))
    for r in rows:
        if not r["box"]:
            continue
        b = [int(v) for v in r["box"].split(",")]
        col = (220, 0, 0) if r["thing"] else (240, 140, 0)
        d.rectangle(b, outline=col, width=3)
        d.text((b[0], b[1] - 12), r["locus"].split(".", 1)[1], fill=col)
        if r["thing"] in cands:
            t = cands[r["thing"]][4]
            d.line([((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), ((t[0] + t[2]) / 2, (t[1] + t[3]) / 2)], fill=col, width=2)
    k = width / W
    im.resize((width, round(H * k))).save(out, quality=82)
    print(out)
    return 0


def self_test():
    fails = []

    def expect(name, ok):
        if not ok:
            fails.append(name)

    cands = [("p.a", "creature", "a bird", "likely", [100, 100, 300, 300]),
             ("p.b", "plant", "x", "", [500, 100, 700, 300]),
             ("p.c", "place", "frame", "", [0, 0, 1000, 1500])]
    t, g = match([150, 150, 200, 170], cands, 1000 * 1500)
    expect("a label inside a drawing's box is matched to it", t and t[0] == "p.a" and g == 0)
    t, g = match([320, 150, 360, 170], cands, 1000 * 1500)
    expect("a label just beside a drawing is matched to it, with its gap", t and t[0] == "p.a" and g == 20)
    t, g = match([800, 1300, 840, 1320], cands, 1000 * 1500)
    expect("a label far from every box but inside a whole-page frame falls to the frame", t and t[0] == "p.c")
    t, g = match([800, 1300, 840, 1320], cands[:2], 1000 * 1500)
    expect("a label far from every box is matched to none", t is None)
    nested = cands + [("p.d", "specimen", "", "", [120, 120, 180, 180])]
    t, g = match([130, 130, 150, 150], nested, 1000 * 1500)
    ring = [("z.a", "zodiac sign", "Aries", "", [400, 600, 700, 850]), ("z.b", "figure", "women", "", [50, 180, 970, 1220])]
    tr, gr = match([720, 700, 760, 720], ring, 1000 * 1500)
    expect("a label in the ring of women, just outside the sign, goes to the women", tr[0] == "z.b")
    expect("the smallest box holding the label wins (a specimen inside its row)", t[0] == "p.d")
    got = pf_place([("x.1", "otaly"), ("x.2", "okal")], [(0, "daiin", [0, 0, 1, 1]), (1, "otaly", [1, 1, 2, 2]),
                                                          (2, "okal", [2, 2, 3, 3]), (3, "okal", [4, 4, 5, 5])], set())
    expect("PangolinForge words are matched by EVA in page order", got["x.1"][0] == [1, 1, 2, 2] and got["x.2"][0] == [2, 2, 3, 3])
    got = pf_place([("x.1", "qqqq")], [(0, "daiin", [0, 0, 1, 1])], set())
    expect("a label whose reading matches no PangolinForge word is not placed", got == {})
    lines = {"p.1": ("L0", ["otaly"]), "p.2": ("P0", ["daiin"])}
    rows = [{"locus": "p.1", "page": "p", "thing": "p.a", "thing_kind": "creature", "placed_by": "boxes", "box": "10,10,50,30", "matched_by": "place"}]
    expect("a good row passes the check", check_rows(rows, lines, {("drawing", "p.a"): "p"}, {"p": (1000, 1500)}) == [])
    expect("a missing label is a fault", check_rows([], lines, {}, {"p": (1000, 1500)}) != [])
    bad = [dict(rows[0], thing="q.z")]
    expect("a match to no known thing is a fault", check_rows(bad, lines, {("drawing", "p.a"): "p"}, {"p": (1000, 1500)}) != [])
    bad = [dict(rows[0], box="900,10,1200,30")]
    expect("a drawing and a plant row lettered alike are told apart by kind",
           check_rows([dict(rows[0], thing_kind="plant")], lines, {("drawing", "p.a"): "p"}, {"p": (1000, 1500)}) != [])
    expect("a box off its page is a fault", check_rows(bad, lines, {("drawing", "p.a"): "p"}, {"p": (1000, 1500)}) != [])
    bad = [dict(rows[0], placed_by="unplaced", box="")]
    expect("a match with no placing and no fix is a fault", check_rows(bad, lines, {("drawing", "p.a"): "p"}, {"p": (1000, 1500)}) != [])
    plants = [{"id": "f88r.a", "box": "100,100,600,400"}]
    expect("a specimen inside its row passes", check_specimens([{"id": "f88r.a1", "row": "f88r.a", "box": "120,120,200,380"}], plants) == [])
    expect("a specimen outside its row is a fault", check_specimens([{"id": "f88r.a1", "row": "f88r.a", "box": "620,120,700,380"}], plants) != [])
    expect("a PangolinForge word on one of our boxed paragraph words is not free for a label",
           on_any([10, 10, 20, 20], [[0, 0, 30, 30]]) and not on_any([40, 40, 50, 50], [[0, 0, 30, 30]]))
    got = pf_place([("x.1", "dar")], [(0, "dal", [0, 0, 1, 1])], set())
    expect("a short label needs a closer reading", got == {})
    src = [(i, e, [x * 2 + 5, y * 2 + 5, x * 2 + 25, y * 2 + 15]) for i, (e, x, y) in
           enumerate([("otaly", 10, 10), ("okeey", 50, 10), ("daiin", 90, 10), ("chedy", 10, 60), ("qokey", 50, 60),
                      ("shedy", 90, 60), ("otedy", 10, 110), ("chody", 50, 110), ("sheol", 90, 110)])]
    ours = [(e, [x, y, x + 10, y + 5]) for e, x, y in [("otaly", 10, 10), ("okeey", 50, 10), ("daiin", 90, 10),
            ("chedy", 10, 60), ("qokey", 50, 60), ("shedy", 90, 60), ("otedy", 10, 110), ("chody", 50, 110), ("sheol", 90, 110)]]
    f = refit(src + [(9, "qokal", [205, 205, 225, 215])], ours + [("qokal", [10, 10, 20, 15])])
    expect("a refit lays PangolinForge's words back on ours, a chance match dropped", f and abs(f[0] - 0.5) < 1e-6 and f[5] < 1e-6)
    expect("no refit from fewer than 8 shared words", refit(src[:5], ours[:5]) is None)
    st = strips([100, 100, 700, 400], [("q.2", [400, 120, 460, 140]), ("q.1", [150, 110, 210, 130])])
    expect("a row's strips run from each label down, halfway to the next", st == [("q.1", [100, 110, 305, 400]), ("q.2", [305, 120, 520, 400])])
    st = strips([100, 100, 700, 400], [("q.1", [150, 110, 210, 130]), ("q.3", [400, 370, 460, 390])])
    expect("a label at a row's foot stands under the strip above it", st == [("q.1", [100, 110, 270, 400]), ("q.3", [340, 100, 520, 390])])
    note = {c: "x" for c in LATIN_COLS}
    note["page"] = "p"
    expect("a credited Latin note passes", check_latin([note], {"p": 1}) == [])
    expect("a Latin note with no credit is a fault", check_latin([dict(note, credit="")], {"p": 1}) != [])
    pg, pr = parse_fragments(["f99r, row 1", "", "| 80", "Fragment 80 shows some similarity with the plant on",
                              "f51r [-> ../q07/index.html#f51r].", "f102r1, row 3", "| 203",
                              "Fragment 203 appears to be the same plant as on", "f37v [-> ../q05/index.html#f37v];"])
    expect("Petersen's fragments are read with their page and herbal pair",
           pg == {80: "f99r", 203: "f102r1"} and pr == [(80, "f51r", "similar"), (203, "f37v", "same")])
    planted = [{"name": n, "words": {"qokeedy", f"w{i}"} if n == "Aries" else {f"w{i}", f"v{i}"}}
               for i, n in enumerate(["Aries"] * 4 + [f"thing{i}" for i in range(36)])]
    rows_, S_, pS_ = score_matches(planted, shuffles=200)
    aries = [r for r in rows_ if r[0] == "Aries"][0]
    expect("a planted name that recurs with its pictures scores high", aries[1] == "qokeedy" and aries[2] == 4 and aries[4] < 0.05)
    flat = [{"name": n, "words": {f"w{i}"}} for i, n in enumerate(["Aries"] * 4 + [f"thing{i}" for i in range(36)])]
    rows_, S_, pS_ = score_matches(flat, shuffles=200)
    expect("a set with nothing planted scores near zero", S_ == 0 and pS_ == 1.0)
    expect("Bax's values read kooiin as kaaur and leave signs he gives none as gaps", bax_read("kooiin") == "kaaur" and bax_read("pchor") == "???ar")
    expect("a reading matches a name whose consonants it opens, and not one it does not",
           bax_match("kaur", "kaur") and bax_match("kaur", "kharwa") and not bax_match("kaur", "viola") and not bax_match("?a?ar", "x"))
    import random as _r
    rg = _r.Random(1)
    filler = [f"f{rg.randrange(40)}" for _ in range(2000)]
    parts_ = [filler[i * 100:(i + 1) * 100] for i in range(20)]
    for j in (3, 4, 5):
        parts_[j] = parts_[j][:80] + ["topica"] * 20
    sc_ = mz_scores(parts_, shuffles=60)
    expect("a planted topic word gathers on its pages and scores high", sc_["topica"][4] < 0.02 and sc_["topica"][3] > 0.01)
    flat_ = [w for p_ in parts_ for w in p_]
    _r.Random(2).shuffle(flat_)
    sc2 = mz_scores([flat_[i * 100:(i + 1) * 100] for i in range(20)], shuffles=60)
    expect("the same word in a shuffled copy scores near zero", abs(sc2["topica"][3]) < 0.003)
    pg_ = {"p": ("p", "x.jpg", 1000, 1500)}
    th_ = web_things([{"thing": "p.a", "thing_kind": "creature", "named": "a bird", "verdict": "likely", "page": "p",
                       "set": "development", "locus": "p.1", "eva": "otaly", "placed_by": "boxes", "box": "10,10,50,30"}],
                     pg_, {}, {"p": "https://x/iiif/2/1/full/full/0/default.jpg"},
                     {("drawing", "p.a"): {"id": "p.a", "page": "p", "box": "100,100,300,300"}})
    expect("every anchor on the web page has its picture", len(th_) == 1 and th_[0]["iiif"] == "https://x/iiif/2/1"
           and th_[0]["region"] == [100, 100, 200, 200] and th_[0]["labels"][0]["region"] == [10, 10, 40, 20])
    expect("the Rosettes circles map to their nine drawings", sorted(ROS_CIRCLE.values()) == [f"fRos.{c}" for c in "abcdefghi"])
    for f in fails:
        print("FAIL", f)
    print(f"self-test: {33 - len(fails)} of 33 passed")
    return 1 if fails else 0


PAIRS = ROOT / "anchors" / "anchor-pairs.tsv"
VNU = ROOT / "sources" / "voynich-nu" / "text"
PAIR_COLS = ["kind", "pharma_page", "fragment", "strength", "herbal_page", "herbal_plant", "label", "eva", "set",
             "on_herbal_page", "best_herbal_word", "likeness", "herbal_pages_with_word"]
ZODIAC = ["f70v2", "f70v1", "f71r", "f71v", "f72r1", "f72r2", "f72r3", "f72v3", "f72v2", "f72v1", "f73r", "f73v"]


def fragment_pairs():
    """Petersen's fragments as voynich.nu lists them on the pharmaceutical pages: fragment -> its page, and each
    fragment said to look like a herbal plant -> (fragment, herbal page, strength 'same' or 'similar')."""
    page_of, pairs = {}, []
    for q in ("q15", "q19"):
        f = VNU / q / "index.txt"
        if f.exists():
            a, b = parse_fragments(f.read_text(encoding="utf-8").splitlines())
            page_of.update(a)
            pairs += b
    return page_of, pairs


def parse_fragments(lines):
    page_of, pairs, cur = {}, [], None
    for i, l in enumerate(lines):
        m = re.match(r"^(f\d+[rv]\d?), row \d+", l)
        if m:
            cur = m.group(1)
        m = re.match(r"^\| (\d+)\s*$", l)
        if m and cur:
            page_of[int(m.group(1))] = cur
        m = re.match(r"^Fragment (\d+) (shows some similarity with|appears to be the same plant as on)", l)
        if m:
            tail = " ".join(lines[i:i + 3])
            for h in re.findall(r"\b(f\d+[rv]\d?) \[->", tail)[:2]:
                pairs.append((int(m.group(1)), h, "same" if "same" in m.group(2) else "similar"))
    return page_of, pairs


def label_fragments():
    """label locus -> Petersen's fragment number, from ZL's comment on the label (<!214a>), where it gives one."""
    out = {}
    for f in (ROOT / "text").glob("f*.txt"):
        for l in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"<(f[^.>]+\.\d+),[^>]*L[^>]*>\s*<!(\d+)[a-z]?>", l)
            if m:
                out[m.group(1)] = int(m.group(2))
    return out


def page_words(lines):
    out = {}
    for loc, (unit, ws) in lines.items():
        out.setdefault(loc.split(".")[0], []).extend(ws)
    return out


def herbal_pages():
    return {r["page"] for r in dr.read_tsv(HOLDOUT) if r["section"] == "H"}


def build_pairs():
    lines = dr.text_lines()
    words = page_words(lines)
    sets = holdout_sets()
    herbal = sorted(herbal_pages())
    plant_of = {}
    for p in dr.read_tsv(PLANTS):
        plant_of.setdefault(p["page"], f"{p['plant']} ({p['verdict']})" if p["plant"] else p["verdict"])
    page_of, pairs = fragment_pairs()
    frag_label = label_fragments()
    labels_of = {}
    for loc, fr in frag_label.items():
        labels_of.setdefault((loc.split(".")[0], fr), []).append(loc)
    out = []
    for fr, h, strength in pairs:
        pp = page_of.get(fr, "")
        locs = labels_of.get((pp, fr), [])
        level = "fragment"
        if not locs:
            # no fragment number in ZL here: every plant label on the pharmaceutical page stands in, at page level
            locs = [l for l, (u, ws) in lines.items() if l.split(".")[0] == pp and u in ("Lf", "Lp", "L0") and ws]
            level = "page"
        if not locs:
            out.append({"kind": "pharma-herbal", "pharma_page": pp, "fragment": str(fr), "strength": strength,
                        "herbal_page": h, "herbal_plant": plant_of.get(h, ""), "label": "", "eva": "",
                        "set": "final" if "final" in (sets.get(pp), sets.get(h)) else "development",
                        "on_herbal_page": "", "best_herbal_word": "", "likeness": "", "herbal_pages_with_word": ""})
            continue
        for loc in locs:
            eva = ".".join(lines[loc][1])
            first = lines[loc][1][0] if lines[loc][1] else ""
            hw = words.get(h, [])
            best = max(hw, key=lambda w: difflib.SequenceMatcher(None, first, w).ratio()) if hw and first else ""
            n = sum(1 for p in herbal if first in words.get(p, []))
            out.append({"kind": "pharma-herbal", "pharma_page": pp, "fragment": str(fr), "strength": f"{strength}, {level}",
                        "herbal_page": h, "herbal_plant": plant_of.get(h, ""), "label": loc, "eva": eva,
                        "set": "final" if "final" in (sets.get(pp), sets.get(h)) else "development",
                        "on_herbal_page": str(hw.count(first)),
                        "best_herbal_word": best,
                        "likeness": f"{difflib.SequenceMatcher(None, first, best).ratio():.2f}" if best else "",
                        "herbal_pages_with_word": str(n)})
    # the zodiac labels, each word against the months it is a label in
    zl = {}
    for loc, (unit, ws) in lines.items():
        pg = loc.split(".")[0]
        if pg in ZODIAC and unit.startswith("L"):
            for w in ws:
                zl.setdefault(w, []).append(pg)
    sign = {r["page"]: r["named"] for r in dr.read_tsv(dr.DRAWINGS) if r["kind"] == "zodiac sign"}
    for w, pgs in sorted(zl.items(), key=lambda kv: (-len(set(kv[1])), kv[0])):
        if len(set(pgs)) < 2:
            continue
        out.append({"kind": "zodiac", "pharma_page": "", "fragment": "", "strength": "",
                    "herbal_page": ";".join(f"{p} {sign.get(p, '')}" for p in sorted(set(pgs), key=ZODIAC.index)),
                    "herbal_plant": "", "label": str(len(pgs)), "eva": w,
                    "set": "final" if any(sets.get(p) == "final" for p in pgs) else "development",
                    "on_herbal_page": "", "best_herbal_word": "", "likeness": "", "herbal_pages_with_word": ""})
    return out


def pair_finding(rows, lines):
    """Development pages only. Pharmaceutical: of the labels tied to a fragment (and, apart, of the page-level labels),
    how many have their first word on the paired herbal page, against the chance line (the same word's share of all
    development herbal pages). Zodiac: the label words two pages of the same sign share, against two pages of
    different signs. -> dict"""
    sets = holdout_sets()
    herbal = [p for p in herbal_pages() if sets.get(p) == "development"]
    out = {}
    for level in ("fragment", "page"):
        dev = [r for r in rows if r["kind"] == "pharma-herbal" and r["label"] and r["set"] == "development"
               and r["strength"].endswith(level)]
        hit = sum(1 for r in dev if int(r["on_herbal_page"]) > 0)
        chance = sum(int(r["herbal_pages_with_word"]) for r in dev) / max(1, len(herbal))
        out[level] = (len(dev), hit, chance)
    sign = {r["page"]: r["named"] for r in dr.read_tsv(dr.DRAWINGS) if r["kind"] == "zodiac sign"}
    zp = [p for p in ZODIAC if sets.get(p) == "development"]
    lab = {p: {w for l, (u, ws) in lines.items() if l.split(".")[0] == p and u.startswith("L") for w in ws} for p in zp}
    same, diff = [], []
    for i, a in enumerate(zp):
        for b in zp[i + 1:]:
            j = len(lab[a] & lab[b]) / max(1, len(lab[a] | lab[b]))
            (same if sign.get(a) == sign.get(b) else diff).append(j)
    # the chance line: the sign names shuffled among the pages, 2,000 times, seed fixed
    import random
    real = sum(same) / max(1, len(same))
    jac = {}
    for i, a in enumerate(zp):
        for b in zp[i + 1:]:
            jac[(a, b)] = jac[(b, a)] = len(lab[a] & lab[b]) / max(1, len(lab[a] | lab[b]))
    names = [sign.get(p) for p in zp]
    rng, ge, n = random.Random(20261116), 0, 2000
    for _ in range(n):
        rng.shuffle(names)
        sm = [jac[(zp[i], zp[j])] for i in range(len(zp)) for j in range(i + 1, len(zp)) if names[i] == names[j]]
        if sm and sum(sm) / len(sm) >= real:
            ge += 1
    out["zodiac"] = (len(same), real, len(diff), sum(diff) / max(1, len(diff)), ge / n)
    return out


def write_pairs():
    rows = build_pairs()
    lines = dr.text_lines()
    fd = pair_finding(rows, lines)
    (n1, h1, c1), (n2, h2, c2) = fd["fragment"], fd["page"]
    zs, zj, zd, zdj, zp_ = fd["zodiac"]
    summary = (f"Development pairs, labels tied by fragment: {n1}, the word on its paired herbal page {h1}, by chance {c1:.2f}; "
               f"labels at page level: {n2}, on the paired herbal page {h2}, by chance {c2:.2f}. Zodiac labels, development "
               f"pages: {zs} pairs of pages of the same sign share {zj:.3f} of their label words (Jaccard), {zd} pairs of "
               f"different signs {zdj:.3f}, the same or more by chance (signs shuffled 2,000 times) p = {zp_:.3f}")
    with open(PAIRS, "w", encoding="utf-8", newline="") as f:
        f.write("# Pairs for the-anchor-words, written by tools/anchors.py --pairs. pharma-herbal: each pharmaceutical "
                "fragment voynich.nu's page descriptions (after Petersen and Knowles) say looks like ('similar') or is "
                "('same') a herbal plant, with the label ZL's comment ties to that fragment (strength '..., fragment'), or, "
                "where ZL gives no fragment number, every plant label on the pharmaceutical page ('..., page'); the "
                "label's first word counted on the herbal page, the most alike word there, and on how many herbal pages "
                "the word stands at all (the chance line). zodiac: each zodiac label word that is a label in two or more "
                "months, with its months (herbal_page column) and its count (label column). set: final if any page is a "
                "final page of holdout.tsv. " + summary + "\n")
        f.write("\t".join(PAIR_COLS) + "\n")
        for r in rows:
            f.write("\t".join(r[c] for c in PAIR_COLS) + "\n")
    print(f"anchor-pairs.tsv: {sum(r['kind'] == 'pharma-herbal' for r in rows)} pharma-herbal rows, "
          f"{sum(r['kind'] == 'zodiac' for r in rows)} zodiac words. " + summary)
    return 0


MATCHES = ROOT / "anchors" / "matches.tsv"
MATCH_COLS = ["name", "kind", "drawn", "items", "pages", "word", "items_with_word", "p", "set", "words_per_item"]


def match_items():
    """Every thing identified secure or likely (drawings.tsv, not the names many rows share; plants.tsv's herbal
    plants), each with the words on and beside it: its labels in anchors.tsv, drawing-words.tsv's label, on and beside
    words, and for a herbal plant its page's first line. -> [{id, name, kind, page, set, words}]"""
    lines = dr.text_lines()
    sets = holdout_sets()
    dw = {}
    for w in dr.read_tsv(dr.WORDS):
        if w["role"] != "repeat":
            dw.setdefault(w["drawing"], set()).update(x for x in w["eva"].split(".") if x)
    lab = {}
    for a in dr.read_tsv(ANCHORS):
        if a["thing"]:
            lab.setdefault((kind_of(a["thing_kind"]), a["thing"]), set()).update(x for x in a["eva"].split(".") if x)
    out = []
    for r in dr.read_tsv(dr.DRAWINGS):
        if r["verdict"] in ("secure", "likely") and r["kind"] != "none" and r["named"] not in dr.GENERIC:
            out.append({"id": r["id"], "name": r["named"], "kind": r["kind"], "page": r["page"],
                        "set": sets.get(r["page"], ""), "words": dw.get(r["id"], set()) | lab.get(("drawing", r["id"]), set())})
    for p in dr.read_tsv(PLANTS):
        if p["verdict"] in ("secure", "likely") and p["plant"]:
            first = [l for l in lines if l.split(".")[0] == p["page"] and lines[l][0].startswith("P")]
            first = sorted(first, key=lambda l: int(l.split(".")[1]))[:1]
            ws = set(lines[first[0]][1]) if first else set()
            out.append({"id": p["id"], "name": p["plant"], "kind": "plant", "page": p["page"], "set": sets.get(p["page"], ""),
                        "words": ws | lab.get(("plant", p["id"]), set())})
    return out


def best_shared(groups):
    """For each name's word sets, the word standing with the most of them. -> {name: (word, count)}"""
    out = {}
    for name, sets_ in groups.items():
        c = {}
        for s in sets_:
            for w in s:
                c[w] = c.get(w, 0) + 1
        out[name] = max(sorted(c.items()), key=lambda kv: kv[1]) if c else ("", 0)
    return out


def score_matches(items, shuffles=1000, seed=20261116):
    """Each name drawn two or more times: the word on or beside the most of its drawings, and how often names
    shuffled among the same drawings give a word shared as widely (p). -> [(name, word, count, n, p)], S, S's p"""
    import random
    names = [it["name"] for it in items]
    words = [it["words"] for it in items]

    def groups(nm):
        g = {}
        for n_, w in zip(nm, words):
            g.setdefault(n_, []).append(w)
        return {k: v for k, v in g.items() if len(v) >= 2}

    real = best_shared(groups(names))
    S = sum(max(0, c - 1) for w, c in real.values())
    sizes = {k: len(v) for k, v in groups(names).items()}
    ge = {k: 0 for k in real}
    geS = 0
    rng = random.Random(seed)
    nm = names[:]
    for _ in range(shuffles):
        rng.shuffle(nm)
        b = best_shared(groups(nm))
        if sum(max(0, c - 1) for w, c in b.values()) >= S:
            geS += 1
        for k in real:
            # the same name's drawings count, shuffled: a random set of that many drawings
            idx = rng.sample(range(len(words)), sizes[k])
            c = best_shared({k: [words[i] for i in idx]})[k][1]
            if c >= real[k][1]:
                ge[k] += 1
    rows = [(k, real[k][0], real[k][1], sizes[k], ge[k] / shuffles) for k in sorted(real)]
    return rows, S, geS / shuffles


def write_matches():
    items = match_items()
    dev = [it for it in items if it["set"] == "development"]
    rows, S, pS = score_matches(dev)
    by = {}
    for it in items:
        by.setdefault(it["name"], []).append(it)
    with open(MATCHES, "w", encoding="utf-8", newline="") as f:
        f.write("# Every thing identified secure or likely, matched to the words on it and beside it, for the-anchor-words, "
                "written by tools/anchors.py --matches. Words: its labels (anchors.tsv), drawing-words.tsv's label, on and "
                "beside words, and a herbal plant's page's first line. A name drawn two or more times on development pages "
                "gets its most shared word, how many of its drawings carry it, and p: how often a random set of as many "
                "identified drawings shares a word as widely (1,000 shuffles, seed 20261116). Names drawn once are listed "
                f"with their words and no score. Whole set: S = {S} (each name's most shared word, counted past its first), "
                f"as much or more with the names shuffled among the drawings p = {pS:.3f}\n")
        f.write("\t".join(MATCH_COLS) + "\n")
        scored = {r[0]: r for r in rows}
        for name in sorted(by, key=lambda n: (-len(by[n]), n)):
            its = by[name]
            r = scored.get(name)
            f.write("\t".join([name, its[0]["kind"], str(len(its)), ";".join(i["id"] for i in its),
                               ";".join(sorted({i["page"] for i in its})), r[1] if r else "",
                               f"{r[2]} of {r[3]}" if r else "", f"{r[4]:.3f}" if r else "",
                               "final" if any(i["set"] == "final" for i in its) else "development",
                               " | ".join(".".join(sorted(i["words"])) or "-" for i in its)]) + "\n")
    print(f"matches.tsv: {len(by)} names, {len(rows)} drawn twice or more on development pages; S = {S}, p = {pS:.3f}")
    for r in rows:
        print(f"  {r[0]}: {r[1] or '-'} on {r[2]} of {r[3]}, p = {r[4]:.3f}")
    return 0


BAX = ROOT / "anchors" / "bax-readings.tsv"
# Bax 2014, Appendix 1 (Figures 36 and 37, pp. 56-57): EVA to his sounds; longer signs first. Signs he gives no value
# (ch, t, p, f, l, q, a lone i, the benched gallows) read as "?".
BAX_VALUES = [("iin", "ur"), ("in", "ir"), ("sh", "x"), ("ee", "oo"), ("k", "k"), ("y", "n"), ("d", "t"), ("r", "r"),
              ("m", "r"), ("n", "r"), ("s", "s"), ("o", "a"), ("a", "u"), ("e", "o")]
BAX_PAGES = {"f16r", "f68r", "f41v", "f2r", "f3v", "f29v", "f27r", "f31r"}
# Period names of each plant, in the languages of ORIGIN.md (Latin, German, Italian, Occitan and French, Greek) and
# Bax's Near Eastern ones (Arabic, Persian, Turkish, Armenian, Georgian), as the herbals and the Arabic pharmacopoeias
# name them; gathered for this test from the standard names, not from one dictionary, so a near miss is checked by hand.
PLANT_NAMES = {
    "water-lily": ["nymphaea", "nenufar", "nilufar", "ninfea", "seeblume", "mummel", "nymphaia", "nilufer"],
    "castor oil plant": ["ricinus", "cataputia", "kiki", "kroton", "kharwa", "khirwa", "bidanjir", "ricino", "wunderbaum"],
    "wild pansy": ["viola", "herba trinitatis", "violette", "veilchen", "banafsaj", "banafsha", "menekse", "ion", "freisamkraut"],
    "herb Paris": ["herba paris", "uva lupina", "uva versa", "einbeere", "solatrum", "erba paris"],
    "black bryony": ["bryonia", "vitis nigra", "tamus", "tamnus", "fashira", "fasira", "schmerwurz", "stickwurz", "brionia", "ampelos melaina"],
    "moonwort": ["lunaria", "lunaria minor", "mondraute", "lunaire", "botrys", "lunaria botrytis"],
    "cornflower or knapweed": ["centaurea", "cyanus", "kentaurion", "knt(a)ron", "kornblume", "fiordaliso", "qanturiyun"],
}


def bax_read(word):
    out, i = "", 0
    while i < len(word):
        for sign, v in BAX_VALUES:
            if word.startswith(sign, i):
                out += v
                i += len(sign)
                break
        else:
            out += "?"
            i += 1
    return out


def skeleton(s):
    """The consonants in order, k kh x ch and q one, t and d one, ? kept as a gap."""
    s = s.lower().replace("ch", "k").replace("kh", "k").replace("x", "k").replace("q", "k").replace("c", "k")
    s = s.replace("d", "t").replace("th", "t").replace("ph", "f").replace("v", "f").replace("w", "")
    return "".join(ch for ch in s if ch not in "aeiouyw -()")


def bax_match(reading, name):
    """A reading matches a name where its first two or more known consonants open the name's skeleton, a gap
    standing for any one consonant."""
    r, n = skeleton(reading), skeleton(name)
    r = r.strip("?")
    if len(r.replace("?", "")) < 2 or len(n) < len(r):
        return False
    return all(a == "?" or a == b for a, b in zip(r, n[:len(r)]))


def write_bax():
    lines = dr.text_lines()
    sets = holdout_sets()
    rows = []
    for p in dr.read_tsv(PLANTS):
        if p["verdict"] not in ("secure", "likely") or not p["plant"] or p["page"] in BAX_PAGES:
            continue
        key = next((k for k in PLANT_NAMES if p["plant"].startswith(k)), None)
        first = sorted([l for l in lines if l.split(".")[0] == p["page"] and lines[l][0].startswith("P")],
                       key=lambda l: int(l.split(".")[1]))[:1]
        if not first or not key:
            continue
        w = lines[first[0]][1][0]
        rd = bax_read(w)
        own = [n for n in PLANT_NAMES[key] if bax_match(rd, n)]
        others = [(k, n) for k, ns in PLANT_NAMES.items() if k != key for n in ns if bax_match(rd, n)]
        rows.append({"page": p["page"], "plant": p["plant"], "set": sets.get(p["page"], ""), "first_word": w, "reading": rd,
                     "own_matches": ";".join(own), "other_matches": ";".join(f"{n} ({k})" for k, n in others),
                     "own_names": str(len(PLANT_NAMES[key])),
                     "other_names": str(sum(len(v) for k, v in PLANT_NAMES.items() if k != key))})
    dev = [r for r in rows if r["set"] == "development"]
    hit = sum(1 for r in dev if r["own_matches"])
    rate_own = sum(len(r["own_matches"].split(";")) if r["own_matches"] else 0 for r in dev) / max(1, sum(int(r["own_names"]) for r in dev))
    rate_oth = sum(len(r["other_matches"].split(";")) if r["other_matches"] else 0 for r in dev) / max(1, sum(int(r["other_names"]) for r in dev))
    cols = ["page", "plant", "set", "first_word", "reading", "own_matches", "other_matches", "own_names", "other_names"]
    with open(BAX, "w", encoding="utf-8", newline="") as f:
        f.write("# Bax's sign values (2014, Appendix 1) applied to the first word of every herbal page whose plant "
                "plants.tsv names secure or likely, his own pages (f16r, f68r, f41v, f2r, f3v, f29v, f27r, f31r) left out; "
                "written by tools/anchors.py --bax for the-anchor-words. reading: his sounds, ? for a sign he gives none; "
                "own_matches: names of that plant (PLANT_NAMES in the tool) whose consonants the reading's first two or more "
                "open; other_matches: the same against every other plant's names, the chance line. Development pages: "
                f"{hit} of {len(dev)} readings match a name of their own plant; per name tried, own {rate_own:.3f} against "
                f"others {rate_oth:.3f}\n")
        f.write("\t".join(cols) + "\n")
        for r in rows:
            f.write("\t".join(r[c] for c in cols) + "\n")
    print(f"bax-readings.tsv: {len(rows)} pages, development {len(dev)}: {hit} match their own plant; own rate "
          f"{rate_own:.3f}, others {rate_oth:.3f}")
    for r in rows:
        print(" ", r["page"], r["first_word"], r["reading"], r["own_matches"] or "-", "|", r["other_matches"] or "-")
    return 0


TOPICS = ROOT / "anchors" / "topic-words.tsv"


def mz_scores(parts, shuffles=200, seed=20261116):
    """Montemurro and Zanette's information of each word: the text cut into its parts (pages), a word's entropy over
    the parts against its mean entropy over the same text shuffled. -> {word: (n, H, H_shuffled_mean, I, share of
    shuffles with an entropy as low or lower)}"""
    import math
    import random
    from collections import Counter
    words = [w for p in parts for w in p]
    N = len(words)
    sizes = [len(p) for p in parts]

    def entropies(seq):
        ent, k = {}, 0
        counts = {}
        for j, s in enumerate(sizes):
            for w in seq[k:k + s]:
                counts.setdefault(w, Counter())[j] += 1
            k += s
        for w, c in counts.items():
            n = sum(c.values())
            ent[w] = -sum((v / n) * math.log2(v / n) for v in c.values())
        return ent

    real = entropies(words)
    freq = Counter(words)
    keep = {w for w, n in freq.items() if n > 1}
    tot = {w: 0.0 for w in keep}
    low = {w: 0 for w in keep}
    rng = random.Random(seed)
    seq = words[:]
    for _ in range(shuffles):
        rng.shuffle(seq)
        e = entropies(seq)
        for w in keep:
            tot[w] += e[w]
            if e[w] <= real[w] + 1e-12:
                low[w] += 1
    out = {}
    for w in keep:
        hs = tot[w] / shuffles
        out[w] = (freq[w], real[w], hs, freq[w] / N * (hs - real[w]), low[w] / shuffles)
    return out


def write_topics(shuffles=200):
    from collections import Counter
    lines = dr.text_lines()
    hold = {r["page"]: r for r in dr.read_tsv(HOLDOUT)}
    order = list(dr.all_pages())
    dev = [p for p in order if hold.get(p, {}).get("set") == "development"]
    by_page = {p: [] for p in dev}
    for loc in sorted(lines, key=lambda l: (l.split(".")[0], int(l.split(".")[1]) if l.split(".")[1].isdigit() else 0)):
        pg = loc.split(".")[0]
        if pg in by_page and lines[loc][0].startswith("P"):
            by_page[pg].extend(w for w in lines[loc][1] if "?" not in w)
    parts = [by_page[p] for p in dev if by_page[p]]
    pages = [p for p in dev if by_page[p]]
    sc = mz_scores(parts, shuffles)
    shows = {}
    for r in dr.read_tsv(dr.DRAWINGS):
        if r["named"] and r["kind"] != "none":
            shows.setdefault(r["page"], set()).add(r["named"])
    for r in dr.read_tsv(PLANTS):
        if r["plant"]:
            shows.setdefault(r["page"], set()).add(r["plant"])
    labels = {w for loc, (u, ws) in lines.items() if u.startswith("L") for w in ws}
    rows = []
    for w, (n, H, Hs, I, p) in sc.items():
        pg = [pages[j] for j, part in enumerate(parts) if w in part]
        sec = Counter(hold[x]["section"] for x in pg)
        hand = Counter(hold[x]["hand"] for x in pg)
        rows.append({"word": w, "count": n, "pages": len(pg), "I": I, "H": H, "H_shuffled": Hs, "p": p,
                     "strong": p < 0.01, "sections": sec, "hands": hand, "page_list": pg,
                     "label": w in labels, "shows": Counter(s for x in pg for s in shows.get(x, ()))})
    rows.sort(key=lambda r: -r["I"])
    # split by hand: each hand's pages scored alone, so a word that gathers only because one scribe uses it does not
    # pass for a topic; a strong word follows its topic where it still gathers (p under 0.01) within its main hand
    within = {}
    for hd in sorted({hold[x]["hand"] for x in pages}):
        hp = [j for j, x in enumerate(pages) if hold[x]["hand"] == hd]
        if len(hp) >= 5:
            within[hd] = mz_scores([parts[j] for j in hp], shuffles)
    for r in rows:
        hd = r["hands"].most_common(1)[0][0]
        w = within.get(hd, {}).get(r["word"])
        r["within"] = (hd, w[4] if w else None)
        r["follows"] = "" if not r["strong"] else ("topic" if w and w[4] < 0.01 else "hand")
    cols = ["word", "eva", "count", "pages", "information", "entropy", "entropy_shuffled", "p", "strong", "sections",
            "hands", "within_main_hand_p", "follows", "also_label", "what_the_pages_show", "page_list", "signs"]
    with open(TOPICS, "w", encoding="utf-8", newline="") as f:
        f.write("# The words that gather by topic, for the-anchor-words, written by tools/anchors.py --topics: every word "
                "occurring more than once in the paragraph text of holdout.tsv's development pages, cut into its pages "
                f"({len(pages)} pages, {sum(map(len, parts))} words). information: Montemurro and Zanette's, the word's "
                f"share of the text times its mean entropy over {shuffles} shuffles of the text less its entropy over the pages "
                "(bits); p: the share of shuffles with an entropy as low or lower; strong: p under 0.01 (the 99th "
                "percentile, fixed in the design). sections and hands: its pages by holdout.tsv's section and hand; "
                "within_main_hand_p: the same p with only its commonest hand's pages scored; follows: for a strong word, "
                "topic where it still gathers within that hand (p under 0.01), else hand (a scribe's habit); "
                "what_the_pages_show: the drawings and plants named on its pages, commonest first (strong words only); "
                "signs: the word in our signs waits on glyphs/words.tsv (the-glyph-catalog)\n")
        f.write("\t".join(cols) + "\n")
        for r in rows:
            f.write("\t".join([r["word"], r["word"], str(r["count"]), str(r["pages"]), f"{r['I']:.5f}", f"{r['H']:.3f}",
                               f"{r['H_shuffled']:.3f}", f"{r['p']:.3f}", "yes" if r["strong"] else "",
                               ";".join(f"{k} {v}" for k, v in r["sections"].most_common()),
                               ";".join(f"{k} {v}" for k, v in r["hands"].most_common()),
                               f"hand {r['within'][0]}: {r['within'][1]:.3f}" if r["within"][1] is not None else "",
                               r["follows"], "yes" if r["label"] else "",
                               ";".join(f"{k} ({v})" for k, v in r["shows"].most_common(4)) if r["strong"] else "",
                               ";".join(r["page_list"]) if r["strong"] else "", ""]) + "\n")
    strong = [r for r in rows if r["strong"]]
    topic = [r for r in strong if r["follows"] == "topic"]
    print(f"topic-words.tsv: {len(rows)} words over {len(pages)} development pages, {len(strong)} strongly gathered, "
          f"{len(topic)} still gathered within their hand")
    for r in topic[:40]:
        print(f"  {r['word']:12} n={r['count']:4} pages={r['pages']:3} I={r['I']:.5f} {dict(r['sections'].most_common(3))} "
              f"hand {r['within'][0]} p={r['within'][1]:.3f} label={r['label']} shows {r['shows'].most_common(2)}")
    return 0


WEB = ROOT / "web" / "site" / "data" / "anchors.json"
WEB_KINDS = [("zodiac sign", "Zodiac signs"), ("star", "Suns, moons and stars"), ("specimen", "Pharmaceutical specimens"),
             ("plant", "Herbal plants"), ("object", "Jars and objects"), ("creature", "Creatures"), ("figure", "Figures"),
             ("diagram", "Wheels and diagrams"), ("place", "The Rosettes"), ("water", "Pools and pipes"), ("building", "The castle")]


def web_things(anchors, pages, panels, yale, things_by_key):
    """The labelled things for ryanallen.com/voynich/anchors.html: each thing with its picture (Yale's IIIF region)
    and the labels tied to it, grouped by kind. -> [dict]"""
    out = {}
    for a in anchors:
        if not a["thing"]:
            continue
        key = (kind_of(a["thing_kind"]), a["thing"])
        t = things_by_key.get(key)
        if not t:
            continue
        if key not in out:
            base, region = dr.full_region(t, pages, panels, yale)
            out[key] = {"id": a["thing"], "kind": a["thing_kind"], "named": a["named"], "verdict": a["verdict"],
                        "page": a["page"], "set": a["set"], "iiif": base, "region": region, "labels": []}
        lab = {"locus": a["locus"], "eva": a["eva"], "by": a["placed_by"].split(" ")[0]}
        if a["box"]:
            _, lab["region"] = dr.full_region({"page": a["page"], "box": a["box"]}, pages, panels, yale)
        out[key]["labels"].append(lab)
    order = [k for k, _ in WEB_KINDS]
    rows = sorted(out.values(), key=lambda r: (order.index(r["kind"]) if r["kind"] in order else 99,
                                              list(pages).index(r["page"]) if r["page"] in pages else 0, r["id"]))
    return rows


def write_web():
    import json
    pages = dr.all_pages()
    panels = dr.read_panels()
    yale = {r["folio"]: r["image"] for r in dr.read_tsv(dr.YALE)}
    keyed = {("drawing", r["id"]): r for r in dr.read_tsv(dr.DRAWINGS) if r["box"]}
    keyed.update({("plant", r["id"]): r for r in dr.read_tsv(PLANTS) if r["box"]})
    keyed.update({("specimen", r["id"]): r for r in dr.read_tsv(SPECIMENS) if r["box"]})
    anchors = dr.read_tsv(ANCHORS)
    things = web_things(anchors, pages, panels, yale, keyed)
    unmatched = [{"locus": a["locus"], "eva": a["eva"], "page": a["page"], "why": a["matched_by"] or a["placed_by"]}
                 for a in anchors if not a["thing"]]
    from collections import Counter
    size = Counter(r["section"] for r in dr.read_tsv(HOLDOUT) if r["set"] == "development")

    def keeps_to(secs):
        """The section a word stands on the largest share of the pages of."""
        rates = [(int(n) / max(1, size[k]), k) for k, n in (x.split() for x in secs.split(";") if x)]
        return max(rates)[1] if rates else ""

    topics = [{"word": r["word"], "count": int(r["count"]), "pages": int(r["pages"]), "sections": r["sections"],
               "keeps_to": keeps_to(r["sections"]),
               "hands": r["hands"], "within": r["within_main_hand_p"], "label": bool(r["also_label"]),
               "shows": r["what_the_pages_show"], "page_list": r["page_list"].split(";") if r["page_list"] else []}
              for r in dr.read_tsv(TOPICS) if r["follows"] == "topic"]
    matches = [{"name": r["name"], "kind": r["kind"], "drawn": int(r["drawn"]), "pages": r["pages"], "word": r["word"],
                "with": r["items_with_word"], "p": r["p"]} for r in dr.read_tsv(MATCHES) if r["p"]]
    pairs = [{"pharma": r["pharma_page"], "fragment": r["fragment"], "strength": r["strength"], "herbal": r["herbal_page"],
              "plant": r["herbal_plant"], "label": r["label"], "eva": r["eva"], "on": r["on_herbal_page"],
              "best": r["best_herbal_word"], "set": r["set"]}
             for r in dr.read_tsv(PAIRS) if r["kind"] == "pharma-herbal" and r["strength"].endswith("fragment")]
    head = lambda f: f.read_text(encoding="utf-8").splitlines()[0] if f.exists() else ""
    data = {"kinds": WEB_KINDS, "things": things, "unmatched": unmatched, "latin": dr.read_tsv(LATIN), "topics": topics,
            "matches": matches, "pairs": pairs, "bax": dr.read_tsv(BAX),
            "summary": {"labels": len(anchors), "placed": sum(a["placed_by"] != "unplaced" for a in anchors),
                        "matched": sum(bool(a["thing"]) for a in anchors), "pairs": head(PAIRS).split(". ")[-3:],
                        "matches": head(MATCHES).split("Whole set: ")[-1]}}
    WEB.write_text(json.dumps(data, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"web/site/data/anchors.json: {len(things)} things, {sum(len(t['labels']) for t in things)} labels, "
          f"{len(unmatched)} unmatched, {len(topics)} topic words, {len(data['latin'])} Latin notes")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", action="store_true")
    ap.add_argument("--web", action="store_true")
    ap.add_argument("--topics", action="store_true")
    ap.add_argument("--bax", action="store_true")
    ap.add_argument("--matches", action="store_true")
    ap.add_argument("--pairs", action="store_true")
    ap.add_argument("--specimens", nargs="*", metavar="PAGE")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--sheet", nargs=2, metavar=("OUT", "PAGE"))
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.specimens is not None:
        return find_specimens(a.specimens)
    if a.labels:
        return write_labels()
    if a.pairs:
        return write_pairs()
    if a.matches:
        return write_matches()
    if a.bax:
        return write_bax()
    if a.topics:
        return write_topics()
    if a.web:
        return write_web()
    if a.sheet:
        return draw_sheet(*a.sheet)
    if a.check:
        return run_check()
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
