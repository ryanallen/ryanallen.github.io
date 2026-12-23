"""Every drawing in the Voynich manuscript that is not a plant, what it shows, and what it is.

    python -I voynich/tools/drawings.py --sheet OUT.jpg f7v f25v ...   # the pages on a 100-pixel grid at 1500 px high, with drawings.tsv's boxes
    python -I voynich/tools/drawings.py --check                         # hold drawings.tsv to the pages, every drawing to its verdict, and drawings-proposed.tsv to drawings.tsv
    python -I voynich/tools/drawings.py --words                         # write drawing-words.tsv, the words to match for each secure or likely drawing
    python -I voynich/tools/drawings.py --web                           # write web/site/data/drawings.json for ryanallen.com/voynich/drawings.html
    python -I voynich/tools/drawings.py --self-test

drawings.tsv is one row per drawing: its id (page and a letter, `f7v.a`), the ZL
page, its Yale image, its box on the page (a foldout's own panel) scaled to
SHEET px high, its kind, how many are drawn there, the label loci on or beside
it, the features read off it, and, once phase 2 is done, what it is named, the
verdict (secure, likely, possible, unknown) and the reason. A page with no
drawing but its plants or text has one row of kind `none` and no box, so
every page of the book is shown to have been looked at.
"""

import argparse
import csv
import pathlib
import re
import sys

from PIL import Image, ImageDraw

Image.MAX_IMAGE_PIXELS = None
ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES = ROOT / "pages" / "text-pages.tsv"
YALE = ROOT / "pages" / "pages.tsv"
PANELS = ROOT / "glyphs" / "panels.tsv"
DRAWINGS = ROOT / "drawings" / "drawings.tsv"
PROPOSED = ROOT / "drawings" / "drawings-proposed.tsv"
WORDS = ROOT / "drawings" / "drawing-words.tsv"
WEB = ROOT / "web" / "site" / "data" / "drawings.json"
SHEET = 1500
KINDS = {"creature", "zodiac sign", "star", "figure", "clothing", "object", "building", "place", "water", "diagram", "none"}
COLS = ["id", "page", "image", "box", "kind", "count", "label", "features", "named", "verdict", "reason"]
VERDICTS = {"", "secure", "likely", "possible", "unknown"}


def read_tsv(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t"))


def all_pages():
    """page -> (image, file, width, height) for every page in book order; a foldout panel's own size."""
    files = {r["folio"]: (r["file"], int(r["width"]), int(r["height"])) for r in read_tsv(YALE)}
    panel = {}
    for r in read_tsv(PANELS):
        panel.setdefault((r["image"], r["page"]), [int(v) for v in r["box"].split(",")])
    out = {}
    for p in read_tsv(PAGES):
        img = p["images"].split(";")[0]
        if img not in files:
            continue
        f, w, h = files[img]
        b = panel.get((img, p["page"]))
        if b:
            w, h = b[2] - b[0], b[3] - b[1]
        out[p["page"]] = (img, f, w, h)
    return out


def scaled(w, h):
    return round(w * SHEET / h), SHEET


def page_image(page, pages):
    img, f, w, h = pages[page]
    im = Image.open(ROOT / f).convert("RGB")
    for r in read_tsv(PANELS):
        if r["image"] == img and r["page"] == page:
            im = im.crop([int(v) for v in r["box"].split(",")])
            break
    return im.resize(scaled(w, h))


def sheet(out, pages, width=750):
    pp = all_pages()
    rows = read_tsv(DRAWINGS)
    ims = []
    for page in pages:
        im = page_image(page, pp)
        d = ImageDraw.Draw(im)
        for x in range(0, im.width, 100):
            d.line([(x, 0), (x, im.height)], fill=(0, 120, 255), width=3 if x % 500 == 0 else 1)
            d.text((x + 3, 3), str(x), fill=(0, 0, 255))
        for y in range(0, im.height, 100):
            d.line([(0, y), (im.width, y)], fill=(0, 120, 255), width=3 if y % 500 == 0 else 1)
            d.text((3, y + 3), str(y), fill=(0, 0, 255))
        d.text((im.width // 2, 20), page, fill=(255, 0, 0))
        for r in rows:
            if r["page"] == page and r["box"]:
                b = [int(v) for v in r["box"].split(",")]
                d.rectangle(b, outline=(255, 0, 0), width=5)
                d.text((b[0] + 8, b[1] + 8), r["id"], fill=(255, 0, 0))
        im.thumbnail((width * 2, 1000))
        ims.append(im)
    c = Image.new("RGB", (sum(i.width for i in ims) + 10 * (len(ims) - 1), max(i.height for i in ims)), "white")
    x = 0
    for i in ims:
        c.paste(i, (x, 0))
        x += i.width + 10
    c.save(out, quality=85)


def check(pages, rows, loci, proposed=None):
    bad = []
    ids = set()
    for r in rows:
        if None in r or any(v is None for v in r.values()):
            bad.append(f"{r.get('id')}: a cell too many or missing")
            continue
        if r["id"] in ids:
            bad.append(f"{r['id']}: twice")
        ids.add(r["id"])
        if r["page"] not in pages:
            bad.append(f"{r['id']}: {r['page']} is no page")
            continue
        if not r["id"].startswith(r["page"] + "."):
            bad.append(f"{r['id']}: id does not start with its page")
        img, f, w, h = pages[r["page"]]
        if r["image"] != img:
            bad.append(f"{r['id']}: image {r['image']} is not {r['page']}'s ({img})")
        if r["kind"] not in KINDS:
            bad.append(f"{r['id']}: kind {r['kind']!r}")
        if r["kind"] == "none":
            if r["box"] or r["label"] or r["verdict"]:
                bad.append(f"{r['id']}: a page with nothing drawn has no box, label or verdict")
            continue
        try:
            x0, y0, x1, y1 = [int(v) for v in r["box"].split(",")]
            W, H = scaled(w, h)
            if not (0 <= x0 < x1 <= W and 0 <= y0 < y1 <= H):
                bad.append(f"{r['id']}: box {r['box']} outside its {W} x {H} page")
        except ValueError:
            bad.append(f"{r['id']}: box {r['box']!r}")
        if not re.fullmatch(r"[1-9]\d*", r["count"]):
            bad.append(f"{r['id']}: count {r['count']!r} is no whole number")
        for l in filter(None, r["label"].split(";")):
            if l.strip() not in loci:
                bad.append(f"{r['id']}: label {l} is no locus in the text")
        if not r["features"].strip():
            bad.append(f"{r['id']}: no features read off it")
        if r["verdict"] not in VERDICTS:
            bad.append(f"{r['id']}: verdict {r['verdict']!r}")
        if r["verdict"] and not r["reason"].strip():
            bad.append(f"{r['id']}: a verdict with no reason")
        if r["verdict"] in ("secure", "likely", "possible") and not r["named"].strip():
            bad.append(f"{r['id']}: a {r['verdict']} verdict naming nothing")
    for p in {r["page"] for r in rows if r["kind"] == "none"}:
        if any(r["page"] == p and r["kind"] != "none" for r in rows):
            bad.append(f"{p}: marked as having nothing drawn, and has drawings")
    drawn = {r["id"] for r in rows if r["kind"] != "none"}
    for p in proposed or []:
        if p.get("drawing") not in drawn:
            bad.append(f"proposal {p.get('named')}: {p.get('drawing')} is no drawing in drawings.tsv")
        if not (p.get("named") or "").strip() or not (p.get("by") or "").strip() or not (p.get("where") or "").strip():
            bad.append(f"proposal {p.get('drawing')} {p.get('named')}: no name or no source")
    return bad


def coverage(pages, rows, upto=None):
    have = {r["page"] for r in rows}
    order = list(pages)
    if upto:
        order = order[:order.index(upto) + 1]
    return [p for p in order if p not in have]


def text_loci():
    out = {}
    for f in (ROOT / "text").glob("*.txt"):
        for l in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"<([^.>]+\.[^,>]+)", l)
            if m:
                out[m.group(1)] = True
    return out


def text_lines():
    """locus -> (unit, [words]) from the transliteration in text/, words split on . and , with the markup taken out."""
    out = {}
    for f in (ROOT / "text").glob("*.txt"):
        for l in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"<([^.>]+\.[^,>]+),([^>]*)>\s*(.*)", l)
            if not m:
                continue
            body = re.sub(r"\[([^:\]]*):[^\]]*\]", r"\1", m.group(3))
            body = re.sub(r"<[^>]*>|@\d+;|[{}!*%$?\[\]]", "", body)
            words = [w for w in re.split(r"[.,\s-]+", body) if w]
            out[m.group(1)] = (m.group(2).lstrip("@+=*&~"), words)
    return out


# Drawings named by what many rows share, whose nearby words name nothing of their own.
GENERIC = {"a pharmacy jar", "a pot", "naked women", "women each holding a star", "stars marking paragraph starts",
           "pools, tubs and pipes", "stars, each labeled", "stars", "rings of text round the face", "a star"}
WORD_COLS = ["drawing", "named", "role", "locus", "word", "eva", "unit"]
NEAR = 30
WIDE = 0.25   # a drawing over this share of its page has the page's text all round it: only its labels are its own


def to_sheet(x, y, panel, h):
    """A full-image pixel to the page's sheet frame (its panel, scaled to SHEET px high)."""
    k = SHEET / h
    return (x - panel[0]) * k, (y - panel[1]) * k


def drawing_words(rows, boxes, pages, panels, lines):
    """The words to match for each secure or likely drawing that names one thing: the words on it and beside it
    by place (glyphs/boxes.tsv), labels marked by their ZL unit, and the words its page repeats far above the book."""
    book, total = {}, 0
    for unit, ws in lines.values():
        for w in ws:
            book[w] = book.get(w, 0) + 1
            total += 1
    out = []
    for r in rows:
        if r["verdict"] not in ("secure", "likely") or r["named"] in GENERIC:
            continue
        img, f, w, h = pages[r["page"]]
        pan = panels.get((img, r["page"]), [0, 0])
        x0, y0, x1, y1 = [int(v) for v in r["box"].split(",")]
        W, H = scaled(w, h)
        wide = (x1 - x0) * (y1 - y0) > WIDE * W * H
        seen = set()
        for b in boxes.get(r["page"], []):
            ax, ay = to_sheet(int(b["x0"]), int(b["y0"]), pan, h)
            bx, by = to_sheet(int(b["x1"]), int(b["y1"]), pan, h)
            cx, cy = (ax + bx) / 2, (ay + by) / 2
            inside = x0 <= cx <= x1 and y0 <= cy <= y1
            near = bx >= x0 - NEAR and ax <= x1 + NEAR and by >= y0 - NEAR and ay <= y1 + NEAR
            if not (inside or near):
                continue
            unit = lines.get(b["locus"], ("", []))[0]
            role = "label" if unit.startswith("L") else ("on" if inside else "beside")
            if wide and role != "label":
                continue
            eva = re.sub(r"@\d+;", "", b["eva"]).replace(",", ".")
            out.append({"drawing": r["id"], "named": r["named"], "role": role, "locus": b["locus"], "word": b["word"],
                        "eva": eva, "unit": unit})
            seen.add(eva)
        page = {}
        for loc, (unit, ws) in lines.items():
            if loc.split(".")[0] == r["page"]:
                for wd in ws:
                    page[wd] = page.get(wd, 0) + 1
        n = sum(page.values())
        for wd, c in sorted(page.items(), key=lambda kv: -kv[1]):
            if c >= 2 and n and c / n >= 3 * book[wd] / total and wd not in seen:
                out.append({"drawing": r["id"], "named": r["named"], "role": "repeat", "locus": r["page"], "word": str(c),
                            "eva": wd, "unit": ""})
    return out


def check_words(words, lines, ids):
    """Every word row on a judged drawing, its locus in the transliteration, its EVA among that locus's words."""
    bad = []
    for w in words:
        if w["drawing"] not in ids:
            bad.append(f"words: {w['drawing']} is no secure or likely drawing")
        if w["role"] not in ("label", "on", "beside", "repeat"):
            bad.append(f"words {w['drawing']}: role {w['role']!r}")
        if w["role"] == "repeat":
            page = [x for loc, (u, ws) in lines.items() if loc.split(".")[0] == w["locus"] for x in ws]
            if w["eva"] not in page:
                bad.append(f"words {w['drawing']}: {w['eva']} is not on {w['locus']}")
            continue
        if w["locus"] not in lines:
            bad.append(f"words {w['drawing']}: {w['locus']} is no locus in the text")
            continue
        have = lines[w["locus"]][1]
        for part in w["eva"].split("."):
            if part and part not in have and not any(part in x or x in part for x in have):
                bad.append(f"words {w['drawing']}: {part} is not in {w['locus']}")
    return bad


def read_boxes():
    out = {}
    for b in read_tsv(ROOT / "glyphs" / "boxes.tsv"):
        out.setdefault(b["page"], []).append(b)
    return out


def read_panels():
    out = {}
    for r in read_tsv(PANELS):
        out.setdefault((r["image"], r["page"]), [int(v) for v in r["box"].split(",")])
    return out


def write_words():
    rows = read_tsv(DRAWINGS)
    words = drawing_words(rows, read_boxes(), all_pages(), read_panels(), text_lines())
    with open(WORDS, "w", encoding="utf-8", newline="") as f:
        f.write("# The words to match for each secure or likely drawing that names one thing, for the anchor words: label and on/beside by place from glyphs/boxes.tsv (word = its number in the line, eva = ZL's reading; a drawing over a quarter of its page keeps only its labels), repeat = a word the page uses at least three times its book rate (word = its count on the page); written by tools/drawings.py --words\n")
        f.write("\t".join(WORD_COLS) + "\n")
        for w in words:
            f.write("\t".join(w[c] for c in WORD_COLS) + "\n")
    print(f"words: {len(words)} rows for {len({w['drawing'] for w in words})} drawings")
    return 0


KIND_ORDER = ["zodiac sign", "creature", "building", "place", "star", "diagram", "figure", "object", "water"]
VERDICT_ORDER = {"secure": 0, "likely": 1, "possible": 2, "unknown": 3}


# Yale coordinates for showing details that extend beyond the boxes used to
# measure distances to words. The zodiac centers still determine the rings.
DISPLAY_REGIONS = {
    "f70v2.a": [1540, 1430, 850, 700],
    "f70v1.a": [1330, 1400, 665, 555],
    "f71r.a": [930, 1420, 860, 735],
    "f71v.a": [1080, 1190, 635, 540],
    "f72r1.a": [2955, 1150, 460, 510],
    "f72r2.a": [4880, 1175, 455, 505],
    "f72r3.a": [6810, 1240, 440, 440],
    "f72v3.a": [1800, 1460, 810, 660],
    "f72v2.a": [4330, 1420, 610, 670],
    "f72v1.a": [1410, 1380, 545, 560],
    "f73r.a": [1020, 1480, 565, 545],
    "f73v.a": [1295, 1390, 595, 590],
    "f86v3.b": [2780, 1520, 1350, 920],
    "f80v.c": [525, 1000, 475, 390],
    "fRos.n": [6550, 370, 345, 305],
    "f89r1.a": [2880, 195, 255, 825],
    "f89r1.b": [2895, 1090, 300, 840],
    "f89r1.c": [2880, 1900, 365, 790],
    "f89r1.d": [2880, 2530, 365, 800],
    "f100r.b": [275, 1600, 300, 680],
    "f101v.c": [285, 1370, 350, 985],
    "f102v1.a": [345, 240, 385, 1240],
    "f102v1.b": [420, 1670, 385, 960],
    "f83r.c": [805, 2240, 700, 840],
}


def full_region(row, pages, panels, yale):
    """A drawing's box on Yale's whole image, and the image's IIIF base: the box is given on its page (a
    foldout's panel alone) scaled to SHEET px high."""
    img, f, w, h = pages[row["page"]]
    x0, y0 = panels.get((img, row["page"]), [0, 0])[:2]
    s = h / SHEET
    bx = [int(v) for v in row["box"].split(",")]
    region = [round(x0 + bx[0] * s), round(y0 + bx[1] * s), round((bx[2] - bx[0]) * s), round((bx[3] - bx[1]) * s)]
    if row.get("kind") in KIND_ORDER:
        region = DISPLAY_REGIONS.get(row.get("id"), region)
    return yale[img].split("/full/", 1)[0], region


def web_rows(rows, proposed, words, order=None):
    """The drawings for ryanallen.com/voynich, grouped by kind then verdict, each with its proposals and its
    own words to match (labels, on and beside; the page's repeated words stay in drawing-words.tsv)."""
    prop, near = {}, {}
    for p in proposed:
        prop.setdefault(p["drawing"], []).append({"named": p["named"], "by": p["by"], "where": p["where"]})
    for w in words:
        if w["role"] != "repeat":
            near.setdefault(w["drawing"], []).append(f"{w['eva']} ({w['role']}, {w['locus']})")
    out = [{"id": r["id"], "page": r["page"], "kind": r["kind"], "count": int(r["count"]), "named": r["named"],
            "verdict": r["verdict"] or "unknown", "features": r["features"], "reason": r["reason"],
            "proposals": prop.get(r["id"], []), "words": near.get(r["id"], [])}
           for r in rows if r["kind"] != "none"]
    out.sort(key=lambda x: (KIND_ORDER.index(x["kind"]) if x["kind"] in KIND_ORDER else 99,
                            VERDICT_ORDER.get(x["verdict"], 4), "" if x["kind"] == "zodiac sign" else x["named"],
                            (order or {}).get(x["page"], 0), x["id"]))
    return out


def write_web():
    import json
    pages = all_pages()
    yale = {r["folio"]: r["image"] for r in read_tsv(YALE)}
    rows = read_tsv(DRAWINGS)
    out = web_rows(rows, read_tsv(PROPOSED), read_tsv(WORDS), {p: i for i, p in enumerate(pages)})
    where = {r["id"]: full_region(r, pages, read_panels(), yale) for r in rows if r["kind"] != "none"}
    for r in out:
        r["iiif"], r["region"] = where[r["id"]]
    WEB.write_text(json.dumps({"kinds": KIND_ORDER, "drawings": out}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"web/site/data/drawings.json: {len(out)} drawings")
    return 0


def unjudged(rows):
    """Drawings with no verdict, or a verdict with no name or reason: every drawing is judged once phase 2 is done."""
    return [f"{r['id']}: no verdict" for r in rows if r["kind"] != "none" and not r["verdict"]]


def run_check(upto=None, verdicts=True):
    pages = all_pages()
    rows = read_tsv(DRAWINGS)
    bad = check(pages, rows, text_loci(), read_tsv(PROPOSED))
    for m in coverage(pages, rows, upto):
        bad.append(f"{m}: not looked at (no row)")
    if verdicts:
        bad += unjudged(rows)
    if WORDS.exists():
        lines = text_lines()
        ids = {r["id"] for r in rows if r["verdict"] in ("secure", "likely") and r["named"] not in GENERIC}
        words = read_tsv(WORDS)
        bad += check_words(words, lines, ids)
        fresh = drawing_words(rows, read_boxes(), pages, read_panels(), lines)
        if [tuple(w[c] for c in WORD_COLS) for w in fresh] != [tuple(w[c] for c in WORD_COLS) for w in words]:
            bad.append("drawing-words.tsv is not what --words writes from drawings.tsv now; run --words")
    for b in bad[:40]:
        print("FAIL", b)
    real = [r for r in rows if r["kind"] != "none"]
    print(f"check: {len(bad)} faults ({len(real)} drawings on {len({r['page'] for r in real})} pages; "
          f"{len({r['page'] for r in rows})} of {len(pages)} pages looked at)")
    return 1 if bad else 0


def self_test():
    fails = 0
    def expect(name, ok):
        nonlocal fails
        if not ok:
            fails += 1
            print("FAIL", name)
    pages = {"f7v": ("f7v", "x.jpg", 2000, 3000), "f8r": ("f8r", "y.jpg", 2000, 3000)}
    row = {c: "" for c in COLS}
    row.update({"id": "f7v.a", "page": "f7v", "image": "f7v", "box": "10,1200,300,1400", "kind": "creature", "count": "1",
                "features": "a small bird, beak open"})
    none = dict({c: "" for c in COLS}, id="f8r.0", page="f8r", image="f8r", kind="none")
    loci = {"f7v.3": True}
    expect("a good row passes", check(pages, [row, none], loci) == [])
    expect("an unknown kind fails", check(pages, [dict(row, kind="dragon")], loci) != [])
    expect("a box outside the page fails", check(pages, [dict(row, box="10,10,1200,1400")], loci) != [])
    expect("a count that is no whole number fails", check(pages, [dict(row, count="many")], loci) != [])
    expect("a label that is no locus fails", check(pages, [dict(row, label="f7v.99")], loci) != [])
    expect("two labels, both loci, pass", check(pages, [dict(row, label="f7v.3;f7v.3")], loci) == [])
    expect("a drawing with no features fails", check(pages, [dict(row, features="")], loci) != [])
    expect("a verdict with no reason fails", check(pages, [dict(row, verdict="likely", named="goldfinch")], loci) != [])
    expect("a likely verdict naming nothing fails", check(pages, [dict(row, verdict="likely", reason="beak")], loci) != [])
    expect("a page marked empty with a box fails", check(pages, [dict(none, box="1,1,5,5")], loci) != [])
    expect("a page marked empty and drawn on fails", check(pages, [dict(none, page="f7v", id="f7v.0", image="f7v"), row], loci) != [])
    expect("a drawing with no verdict is named", unjudged([row]) == ["f7v.a: no verdict"])
    judged = dict(row, named="a bird", verdict="possible", reason="two dark heads on stalks")
    expect("a judged drawing and an empty page pass", unjudged([judged, none]) == [] and check(pages, [judged], loci) == [])
    expect("a verdict outside the four fails", check(pages, [dict(judged, verdict="probable")], loci) != [])
    expect("an unknown verdict needs no name", check(pages, [dict(row, verdict="unknown", reason="nothing names it")], loci) == [])
    good = {"drawing": "f7v.a", "named": "a bird", "by": "the owner", "where": "the ticket"}
    expect("a sourced proposal for a drawing passes", check(pages, [row], loci, [good]) == [])
    expect("a proposal for no drawing fails", check(pages, [row], loci, [dict(good, drawing="f7v.z")]) != [])
    expect("a proposal for a page marked empty fails", check(pages, [row, none], loci, [dict(good, drawing="f8r.0")]) != [])
    expect("a proposal with no source fails", check(pages, [row], loci, [dict(good, where="")]) != [])
    lines = {"f7v.7": ("P0", ["okshodeeen", "chor", "cheor", "shotcho"]), "f7v.8": ("Lz", ["otaly"]),
             "f8r.1": ("P0", ["daiin", "daiin"])}
    bird = dict(judged, verdict="likely", box="100,100,200,200")
    bx = {"f7v": [{"locus": "f7v.7", "word": "3", "eva": "shotcho", "x0": "300", "y0": "300", "x1": "400", "y1": "400"},
                  {"locus": "f7v.8", "word": "1", "eva": "otaly", "x0": "320", "y0": "460", "x1": "400", "y1": "500"},
                  {"locus": "f7v.7", "word": "1", "eva": "okshodeeen", "x0": "1500", "y0": "1500", "x1": "1600", "y1": "1600"}]}
    got = drawing_words([bird], bx, pages, {}, lines)
    expect("a word on the drawing is found by place, one far off is not",
           [(w["role"], w["eva"]) for w in got if w["role"] != "repeat"] == [("on", "shotcho"), ("label", "otaly")])
    expect("a generic drawing gets no words", drawing_words([dict(bird, named="a pharmacy jar")], bx, pages, {}, lines) == [])
    expect("a possible drawing gets no words", drawing_words([dict(bird, verdict="possible")], bx, pages, {}, lines) == [])
    w = {"drawing": "f7v.a", "named": "a bird", "role": "on", "locus": "f7v.7", "word": "3", "eva": "shotcho", "unit": "P0"}
    expect("a word in its locus passes", check_words([w], lines, {"f7v.a"}) == [])
    expect("a word not in its locus fails", check_words([dict(w, eva="qokedy")], lines, {"f7v.a"}) != [])
    expect("a word at no locus fails", check_words([dict(w, locus="f7v.99")], lines, {"f7v.a"}) != [])
    expect("a word on no judged drawing fails", check_words([w], lines, set()) != [])
    expect("a merged word passes part by part", check_words([dict(w, locus="f7v.7", eva="chor.cheor")], lines, {"f7v.a"}) == [])
    fpages = {"f86r": ("f85v+f86r", "z.jpg", 4000, 3000)}
    iiif, reg = full_region({"page": "f86r", "box": "100,150,400,450"}, fpages, {("f85v+f86r", "f86r"): [2000, 50, 4000, 3050]},
                            {"f85v+f86r": "https://x/iiif/2/9/full/full/0/default.jpg"})
    expect("a foldout panel's box lands on the whole image", iiif == "https://x/iiif/2/9" and reg == [2200, 350, 600, 600])
    web = web_rows([dict(judged, kind="creature"), dict(row, id="f7v.b", kind="zodiac sign", verdict="secure", named="Leo", reason="r"), none],
                   [good], [w, dict(w, role="repeat")])
    expect("the site groups by kind first, then verdict, and drops empty pages",
           [x["id"] for x in web] == ["f7v.b", "f7v.a"] and web[1]["proposals"][0]["by"] == "the owner")
    expect("the site shows a drawing's own words, not the page's repeats", web[1]["words"] == ["shotcho (on, f7v.7)"])
    expect("a page with no row is named", coverage(pages, [row]) == ["f8r"] and coverage(pages, [row], "f7v") == [])
    print(f"self-test: {fails} failures")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", nargs="+")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--upto", help="with --check: name only the pages with no row up to this page")
    ap.add_argument("--no-verdicts", dest="verdicts", action="store_false", help="with --check: let drawings stand without a verdict, as while phase 1 boxed them")
    ap.add_argument("--words", action="store_true", help="write drawing-words.tsv")
    ap.add_argument("--web", action="store_true", help="write web/site/data/drawings.json for drawings.html")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.words:
        return write_words()
    if a.web:
        return write_web()
    if a.check:
        return run_check(a.upto, a.verdicts)
    if a.sheet:
        sheet(a.sheet[0], a.sheet[1:])
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
