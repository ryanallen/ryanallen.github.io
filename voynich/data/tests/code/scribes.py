"""The hands of the Voynich manuscript, tested from the ink itself (the-scribes).

    python -I voynich/tools/scribes.py --features     # scribes/features.tsv: each page's letterforms, per sign
    python -I voynich/tools/scribes.py --cluster      # scribes/clusters.tsv and scribes/proposals.tsv
    python -I voynich/tools/scribes.py --check
    python -I voynich/tools/scribes.py --self-test

Each letter of the glyph catalog's key is its own ink: glyphs/key/<locus>.w<word>.npz holds the page coordinates (y, x)
of every inked pixel of the word and the index of the letter it belongs to (-1 for ink no letter claims), in the order
of the word's rows in glyphs/key.tsv. A letter is measured against its line's pitch (glyphs/lines.tsv), so the scale of
the page drops out: its height and width, its slant (the angle of its ink's main axis from the vertical), its stroke
width (twice its area over its boundary), where its ink's mass falls in its box, and a 4 by 4 grid of ink density.
Each measure is averaged per page per sign, so a page's mix of letters, which follows its section, does not enter.
"""

import argparse
import csv
import math
import pathlib
import re
import sys
from collections import defaultdict

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
KEY = ROOT / "glyphs" / "key.tsv"
KEYDIR = ROOT / "glyphs" / "key"
LINES = ROOT / "glyphs" / "lines.tsv"
OUT = ROOT / "scribes"
SIGNS = ["o", "e", "h", "y", "a", "c", "d", "i", "k", "l", "r", "t", "s", "n", "q"]
MIN = 10  # letters of a sign on a page before the page gets a row for it
GRID = 4
NAMES = ["height", "width", "slant", "stroke", "mass_y", "mass_x"] + [f"g{i}{j}" for i in range(GRID) for j in range(GRID)]


def read_tsv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t"))


def measure(ys, xs, pitch):
    """One letter's ink -> its measures (NAMES), or None when it is too small to measure."""
    if len(ys) < 12:
        return None
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    h, w = y1 - y0 + 1, x1 - x0 + 1
    cy, cx = ys.mean(), xs.mean()
    cov = np.cov(np.vstack([xs - cx, ys - cy]))
    vals, vecs = np.linalg.eigh(cov)
    vx, vy = vecs[:, int(np.argmax(vals))]
    if vy < 0:
        vx, vy = -vx, -vy
    slant = -math.degrees(math.atan2(vx, vy))  # 0 upright, positive leaning right (image y runs down)
    grid = np.zeros((h + 2, w + 2), bool)
    grid[ys - y0 + 1, xs - x0 + 1] = True
    inner = grid[1:-1, 1:-1] & grid[:-2, 1:-1] & grid[2:, 1:-1] & grid[1:-1, :-2] & grid[1:-1, 2:]
    boundary = max(1, int(grid[1:-1, 1:-1].sum() - inner.sum()))
    stroke = 2 * len(ys) / boundary
    gy = np.minimum(((ys - y0) * GRID) // h, GRID - 1)
    gx = np.minimum(((xs - x0) * GRID) // w, GRID - 1)
    dens = np.zeros((GRID, GRID))
    np.add.at(dens, (gy, gx), 1)
    dens = dens / dens.sum()
    return [h / pitch, w / pitch, slant, stroke / pitch, (cy - y0) / h, (cx - x0) / w] + dens.ravel().tolist()


def sign_of(eva):
    """The row a key letter counts in: a common sign, or a stacked glyph (c+t+h, letters written over one another,
    the-stacked-glyphs) as a sign of its own, never in the rows of the letters it is built from; else None."""
    if "+" in eva:
        return eva
    return eva if eva in SIGNS else None


def letters(pages=None, halves=False):
    """-> {(page, sign): [(measures, keyed_by_hand)]} from the key's pixel files; with halves, the key is
    (page, sign, half), half 0 for the page's upper lines and 1 for its lower, split at its middle line."""
    pitch = {}
    for l in read_tsv(LINES):
        pitch.setdefault(l["locus"], float(l["pitch"]))
    words = defaultdict(list)
    for r in read_tsv(KEY):
        if pages and r["page"] not in pages:
            continue
        words[(r["page"], r["locus"], r["word"])].append(r)
    lineno = defaultdict(list)
    for (page, locus, _w) in words:
        n = locus.split(".")[-1]
        if n.isdigit():
            lineno[page].append(int(n))
    mid = {p: float(np.median(v)) for p, v in lineno.items()}
    excl = defaultdict(list)
    if (OUT / "excluded.tsv").exists():
        for e in read_tsv(OUT / "excluded.tsv"):
            excl[e["page"]].append(tuple(int(e[k]) for k in ("x0", "y0", "x1", "y1")))
    out = defaultdict(list)
    for (page, locus, word), rows in words.items():
        f = KEYDIR / f"{locus}.w{word}.npz"
        p = pitch.get(locus)
        if not f.exists() or not p:
            continue
        d = np.load(f)
        ys, xs, let = d["y"], d["x"], d["letter"]
        for i, r in enumerate(rows):
            sign = sign_of(r["eva"])
            if not sign:
                continue
            m = let == i
            if excl.get(page) and m.any() and any(x0 <= xs[m].mean() <= x1 and y0 <= ys[m].mean() <= y1 for x0, y0, x1, y1 in excl[page]):
                continue
            v = measure(ys[m], xs[m], p)
            if v and halves:
                n = locus.split(".")[-1]
                if n.isdigit():
                    out[(page, sign, int(int(n) > mid[page]))].append((v, r["source"] in ("hand", "model-checked")))
            elif v:
                out[(page, sign)].append((v, r["source"] in ("hand", "model-checked")))
    return out


def features(pages=None):
    rows = []
    thin = []
    for (page, sign), ls in sorted(letters(pages).items()):
        if len(ls) < MIN:
            thin.append((page, sign, len(ls)))
            continue
        a = np.array([v for v, _ in ls])
        rows.append({"page": page, "sign": sign, "n": len(ls), "n_checked": sum(1 for _, k in ls if k),
                     **{k: f"{x:.4f}" for k, x in zip(NAMES, a.mean(axis=0))}})
    return rows, thin


def write_features():
    rows, thin = features()
    OUT.mkdir(exist_ok=True)
    cols = ["page", "sign", "n", "n_checked"] + NAMES
    with open(OUT / "features.tsv", "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/scribes.py --features from glyphs/key.tsv, glyphs/key/*.npz and glyphs/lines.tsv; "
                f"one row per page per sign seen at least {MIN} times\n")
        w = csv.DictWriter(f, cols, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open(OUT / "thin.tsv", "w", encoding="utf-8", newline="") as f:
        f.write(f"# pages and signs with fewer than {MIN} measurable letters, left out of features.tsv\npage\tsign\tn\n")
        for t in thin:
            f.write("\t".join(map(str, t)) + "\n")
    pages = {r["page"] for r in rows}
    print(f"features.tsv: {len(rows)} rows, {len(pages)} pages; thin: {len(thin)} page-sign pairs")


def check():
    bad = []
    rows = read_tsv(OUT / "features.tsv")
    thin = {(r["page"], r["sign"]) for r in read_tsv(OUT / "thin.tsv")}
    have = {(r["page"], r["sign"]) for r in rows}
    counts = defaultdict(int)
    for r in read_tsv(KEY):
        if sign_of(r["eva"]):
            counts[(r["page"], sign_of(r["eva"]))] += 1
    for key, n in counts.items():
        if n >= MIN and key not in have and key not in thin:
            bad.append(f"{key[0]} {key[1]}: {n} letters, no row and not listed thin")
    if (OUT / "marks.tsv").exists():
        for m in read_tsv(OUT / "marks.tsv"):
            if not all(m.get(k) for k in ("mark", "set", "image", "page", "x0", "y0", "x1", "y1")):
                bad.append(f"marks.tsv: {m.get('mark')} lacks its page, box or set")
            elif not (PAGES_DIR / m["image"]).exists():
                bad.append(f"marks.tsv: {m['mark']} names no image {m['image']}")
    for b in bad[:20]:
        print(b)
    print(f"check: {len(rows)} feature rows, {len(thin)} thin, {len(bad)} faults")
    return 1 if bad else 0


def page_matrix(rows, signs):
    """per-sign feature rows -> (pages, X): each page one vector, its signs' measures side by side, standardized
    per column; a sign a page lacks is filled with the column's mean (0 after standardizing)."""
    by = defaultdict(dict)
    for r in rows:
        by[r["page"]][r["sign"]] = [float(r[k]) for k in NAMES]
    pages = sorted(by)
    cols = [(s, k) for s in signs for k in range(len(NAMES))]
    X = np.full((len(pages), len(cols)), np.nan)
    for i, p in enumerate(pages):
        for j, (s, k) in enumerate(cols):
            if s in by[p]:
                X[i, j] = by[p][s][k]
    mu, sd = np.nanmean(X, 0), np.nanstd(X, 0) + 1e-9
    Z = (X - mu) / sd
    return pages, np.nan_to_num(Z), (mu, sd)


def common_signs(rows, share=0.8):
    pages = {r["page"] for r in rows}
    cnt = defaultdict(int)
    for r in rows:
        cnt[r["sign"]] += 1
    return [s for s in SIGNS if cnt[s] >= share * len(pages)]


def halves_rows(signs, checked_only=False):
    """per-sign feature rows for each page's upper and lower half, as (page, half) -> {sign: measures}"""
    out = defaultdict(dict)
    for (page, sign, half), ls in letters(halves=True).items():
        if sign not in signs:
            continue
        ls = [v for v, k in ls if k or not checked_only]
        if len(ls) >= 5:
            out[(page, half)][sign] = np.mean(ls, axis=0)
    return out


def cluster(checked_only=False):
    """-> (pages, signs, {k: labels}, {k: stability}) with labels from Ward's method cut at k = 2..12"""
    from scipy.cluster.hierarchy import fcluster, linkage
    rows = read_tsv(OUT / "features.tsv")
    if checked_only:
        # rows rebuilt from the hand-keyed and model-checked letters alone
        rows = []
        for (page, sign), ls in letters().items():
            ls = [v for v, k in ls if k]
            if len(ls) >= MIN:
                rows.append({"page": page, "sign": sign, **{k: x for k, x in zip(NAMES, np.mean(ls, axis=0))}})
    signs = common_signs(rows)
    pages, Z, (mu, sd) = page_matrix(rows, signs)
    tree = linkage(Z, "ward")
    halves = halves_rows(signs, checked_only)
    labels, stab = {}, {}
    for k in range(2, 13):
        lab = fcluster(tree, k, "maxclust")
        labels[k] = dict(zip(pages, lab))
        cent = {c: Z[lab == c].mean(0) for c in set(lab)}
        same = tot = 0
        for p in pages:
            hv = []
            for h in (0, 1):
                d = halves.get((p, h))
                if not d or len(d) < len(signs) // 2:
                    break
                v = np.full(len(signs) * len(NAMES), np.nan)
                for i, s in enumerate(signs):
                    if s in d:
                        v[i * len(NAMES):(i + 1) * len(NAMES)] = d[s]
                z = np.nan_to_num((v - mu) / sd)
                mask = ~np.isnan(v)
                hv.append(min(cent, key=lambda c: np.sum((z[mask] - cent[c][mask]) ** 2)))
            if len(hv) == 2:
                tot += 1
                same += hv[0] == hv[1]
        stab[k] = (same / tot if tot else 0.0, tot)
    return pages, signs, labels, stab


PROPOSALS = ["davis", "currier_hand", "currier_language", "kluge_b", "section"]


def proposals():
    """Each proposal as a labeling of the pages from text-pages.tsv (pages it leaves unassigned get None)."""
    tp = {r["page"]: r for r in read_tsv(ROOT / "pages" / "text-pages.tsv")}
    out = {}
    out["davis"] = {p: (r["hand"] if r["hand"] not in ("", "@") else None) for p, r in tp.items()}
    out["currier_hand"] = {p: (r["currier_hand"] or None) for p, r in tp.items()}
    # Grant's two scribes write by language sheet (Reeds, #1500): the two labels are Currier's A and B
    out["currier_language"] = {p: (r["currier"] if r["currier"] in ("A", "B") else None) for p, r in tp.items()}
    # Kluge's three kinds of B (#1639): herbal B and biological B; his split of herbal B into B1 and B2 is not on
    # disk page by page, so herbal B is one label here and the finding says so
    def kb(r):
        if r["currier"] != "B":
            return None
        return {"H": "herbal B", "B": "biological B"}.get(r["illustration"], "other B")
    out["kluge_b"] = {p: kb(r) for p, r in tp.items()}
    out["section"] = {p: r["illustration"] or None for p, r in tp.items()}
    return out, tp


def ari(a, b):
    from sklearn.metrics import adjusted_rand_score
    return adjusted_rand_score(a, b) if len(a) > 1 else float("nan")


def compare(labels, props, tp):
    """-> {(k, proposal): (ari by page, n, ari by bifolio, n)}; a bifolio takes its pages' commonest label"""
    from collections import Counter
    out = {}
    for k, lab in labels.items():
        for name, prop in props.items():
            ps = [p for p in lab if prop.get(p)]
            byp = ari([lab[p] for p in ps], [prop[p] for p in ps])
            bif = defaultdict(list)
            for p in ps:
                bif[(tp[p]["quire"], tp[p]["bifolio"])].append(p)
            a = [Counter(lab[p] for p in v).most_common(1)[0][0] for v in bif.values()]
            b = [Counter(prop[p] for p in v).most_common(1)[0][0] for v in bif.values()]
            out[(k, name)] = (byp, len(ps), ari(a, b), len(bif))
    return out


def write_cluster():
    props, tp = proposals()
    res = {}
    for which, checked in (("all", False), ("checked", True)):
        pages, signs, labels, stab = cluster(checked)
        res[which] = (pages, signs, labels, stab, compare(labels, props, tp))
    pages, signs, labels, stab, comp = res["all"]
    passing = [k for k in labels if stab[k][0] >= 0.95]
    chosen = max(passing) if passing else None
    with open(OUT / "clusters.tsv", "w", encoding="utf-8", newline="") as f:
        f.write(f"# written by tools/scribes.py --cluster: Ward clustering of {len(pages)} pages on signs {', '.join(signs)}, no labels given; "
                f"stability at each cut (a page's halves in one cluster): " + ", ".join(f"{k}: {stab[k][0]:.3f} of {stab[k][1]}" for k in labels)
                + f"; chosen cut {chosen or 'none passes 0.95'}\n")
        f.write("page\t" + "\t".join(f"k{k}" for k in labels) + "\tdavis\tcurrier_hand\tcurrier_language\tsection\n")
        for p in pages:
            r = tp.get(p, {})
            f.write(p + "\t" + "\t".join(str(labels[k][p]) for k in labels) + f"\t{r.get('hand', '')}\t{r.get('currier_hand', '')}\t{r.get('currier', '')}\t{r.get('illustration', '')}\n")
    with open(OUT / "proposals.tsv", "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/scribes.py --cluster: each cut's agreement (adjusted Rand index) with each proposal, by page and by "
                "bifolio; letters: all, or only those keyed by hand or checked\n")
        f.write("letters\tcut\tproposal\tari_page\tpages\tari_bifolio\tbifolios\tstability\n")
        for which in ("all", "checked"):
            _, _, labels_w, stab_w, comp_w = res[which]
            for (k, name), (a, n, b, m) in sorted(comp_w.items()):
                f.write(f"{which}\t{k}\t{name}\t{a:.3f}\t{n}\t{b:.3f}\t{m}\t{stab_w[k][0]:.3f}\n")
    agree = sum(res["all"][2][k][p] == res["all"][2][k][p] for k in [chosen] if k for p in pages)
    best = {name: max(((comp[(k, name)][0], k) for k in labels), default=(0, 0)) for name in props}
    print(f"{len(pages)} pages on {len(signs)} signs; stability by cut: " + ", ".join(f"{k}:{stab[k][0]:.2f}" for k in labels))
    print(f"chosen cut: {chosen}; best agreement by page: " + ", ".join(f"{n} {a:.3f} at k={k}" for n, (a, k) in best.items()))
    if chosen:
        a2 = ari([res['all'][2][chosen][p] for p in pages if p in res['checked'][2][chosen]],
                 [res['checked'][2][chosen][p] for p in pages if p in res['checked'][2][chosen]])
        print(f"all letters against checked letters alone at k={chosen}: ARI {a2:.3f}")
    return res, chosen


PAGES_DIR = ROOT / "sources" / "yale" / "pages"


def ink_of(rgb, k=3.0):
    """The ink in a box of a page image: pixels darker than the box's parchment by k median deviations, specks under
    15 pixels dropped. -> (mask, parchment gray)"""
    from scipy import ndimage
    gray = rgb.mean(axis=2)
    med = np.median(gray)
    mad = np.median(np.abs(gray - med)) + 1e-6
    mask = gray < min(med - k * 1.4826 * mad, 0.85 * med)
    lab, n = ndimage.label(mask)
    if n:
        sizes = ndimage.sum(mask, lab, range(1, n + 1))
        mask = np.isin(lab, 1 + np.flatnonzero(sizes >= 15))
    return mask, med


def ink_measures(rgb, mask, parch):
    """stroke width, slant, darkness (ink gray over parchment gray) and color (ink's red over green, red over blue)"""
    ys, xs = np.nonzero(mask)
    if len(ys) < 30:
        return None
    m = measure(ys, xs, 1.0)
    px = rgb[mask].astype(float)
    r, g, b = px.mean(0)
    return {"ink_px": len(ys), "height_px": int(ys.max() - ys.min() + 1), "stroke_px": round(m[3], 2), "slant": round(m[2], 1),
            "darkness": round(px.mean() / parch, 3), "red_green": round(r / max(g, 1), 3), "red_blue": round(r / max(b, 1), 3)}


def marks_measure():
    """scribes/marks-measures.tsv: each later-hand mark's ink, and the text's letters on the same image beside it"""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    rows = read_tsv(OUT / "marks.tsv")
    out, crops = [], []
    imgs = {}
    for r in rows:
        if r["image"] not in imgs:
            imgs[r["image"]] = np.asarray(Image.open(PAGES_DIR / r["image"]).convert("RGB"))
        im = imgs[r["image"]]
        x0, y0, x1, y1 = (int(r[k]) for k in ("x0", "y0", "x1", "y1"))
        box = im[y0:y1, x0:x1]
        mask, parch = ink_of(box)
        m = ink_measures(box, mask, parch)
        out.append({"mark": r["mark"], "set": r["set"], "page": r["page"], **(m or {})})
        crops.append((r["mark"], box, mask))
    # the text's own letters on the same single-page images, from the key's pixels, for comparison
    text = {}
    pitchless = defaultdict(list)
    for r in read_tsv(KEY):
        pitchless[(r["page"], r["locus"], r["word"])].append(r)
    for r in rows:
        page = r["page"]
        if page in text or "+" in r["image"]:
            continue
        im = imgs[r["image"]]
        ys_all, xs_all = [], []
        for (pg, locus, word), rs in pitchless.items():
            if pg != page:
                continue
            f = KEYDIR / f"{locus}.w{word}.npz"
            if f.exists():
                d = np.load(f)
                keep = d["letter"] >= 0
                ys_all.append(d["y"][keep])
                xs_all.append(d["x"][keep])
        if not ys_all:
            continue
        ys, xs = np.concatenate(ys_all), np.concatenate(xs_all)
        ok = (ys < im.shape[0]) & (xs < im.shape[1])
        px = im[ys[ok], xs[ok]].astype(float)
        parch = np.median(im[::7, ::7].mean(axis=2))
        r_, g_, b_ = px.mean(0)
        text[page] = {"mark": f"text-{page}", "set": "text", "page": page, "ink_px": int(ok.sum()),
                      "darkness": round(px.mean() / parch, 3), "red_green": round(r_ / max(g_, 1), 3), "red_blue": round(r_ / max(b_, 1), 3)}
    out += list(text.values())
    cols = ["mark", "set", "page", "ink_px", "height_px", "stroke_px", "slant", "darkness", "red_green", "red_blue"]
    with open(OUT / "marks-measures.tsv", "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/scribes.py --marks from scribes/marks.tsv on the Yale images; text-<page> rows are the key's letters on the same image\n")
        w = csv.DictWriter(f, cols, delimiter="\t", lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(len(crops), 2, figsize=(5, 1.1 * len(crops)))
    for i, (name, box, mask) in enumerate(crops):
        axes[i, 0].imshow(box)
        axes[i, 1].imshow(mask, cmap="Greys")
        axes[i, 0].set_ylabel(name, rotation=0, ha="right", fontsize=6)
        for a in axes[i]:
            a.set_xticks([])
            a.set_yticks([])
    plt.tight_layout()
    plt.savefig(OUT / "marks.png", dpi=110)
    by = defaultdict(list)
    for o in out:
        if "darkness" in o:
            by[o["set"]].append(o)
    for s, os_ in by.items():
        d = np.mean([o["darkness"] for o in os_])
        rg = np.mean([o["red_green"] for o in os_])
        sw = [o["stroke_px"] for o in os_ if "stroke_px" in o]
        print(f"{s}: {len(os_)} marks, darkness {d:.3f}, red/green {rg:.3f}" + (f", stroke {np.mean(sw):.2f} px" if sw else ""))
    return out


def ink_colors():
    """Each single-image page's text ink, from the key's letter pixels on its Yale image: darkness against the page's
    parchment, red over green, red over blue; clustered alone and set beside the form clusters (Stolfi's warning, #1522)."""
    from PIL import Image
    from scipy.cluster.hierarchy import fcluster, linkage
    Image.MAX_IMAGE_PIXELS = None
    files = {p.stem.split("-", 1)[1]: p for p in PAGES_DIR.glob("*.jpg") if "-" in p.stem}
    words = defaultdict(list)
    for r in read_tsv(KEY):
        words[r["page"]].append((r["locus"], r["word"]))
    rows = []
    for page, ws in sorted(words.items()):
        f = files.get(page)
        if not f:
            continue
        im = np.asarray(Image.open(f).convert("RGB"))
        ys, xs = [], []
        for locus, word in set(ws):
            g = KEYDIR / f"{locus}.w{word}.npz"
            if g.exists():
                d = np.load(g)
                k = d["letter"] >= 0
                ys.append(d["y"][k])
                xs.append(d["x"][k])
        if not ys:
            continue
        ys, xs = np.concatenate(ys), np.concatenate(xs)
        ok = (ys < im.shape[0]) & (xs < im.shape[1])
        if ok.sum() < 1000:
            continue
        px = im[ys[ok], xs[ok]].astype(float)
        parch = np.median(im[::9, ::9].mean(axis=2))
        r, g, b = px.mean(0)
        rows.append((page, px.mean() / parch, r / g, r / b))
    X = np.array([r[1:] for r in rows])
    Z = (X - X.mean(0)) / X.std(0)
    lab = fcluster(linkage(Z, "ward"), 2, "maxclust")
    cl = {r["page"]: r["k2"] for r in read_tsv(OUT / "clusters.tsv")}
    props, tp = proposals()
    pages = [r[0] for r in rows]
    with open(OUT / "ink.tsv", "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/scribes.py --ink: each single-image page's text ink on its Yale image, and its cluster by ink color alone (k=2)\n")
        f.write("page\tdarkness\tred_green\tred_blue\tink_cluster\tform_cluster\tcurrier_language\n")
        for (p, d, rg, rb), c in zip(rows, lab):
            f.write(f"{p}\t{d:.3f}\t{rg:.3f}\t{rb:.3f}\t{c}\t{cl.get(p, '')}\t{tp.get(p, {}).get('currier', '')}\n")
    both = [i for i, p in enumerate(pages) if p in cl]
    a_form = ari([lab[i] for i in both], [cl[pages[i]] for i in both])
    lang = [i for i, p in enumerate(pages) if props["currier_language"].get(p)]
    a_lang = ari([lab[i] for i in lang], [props["currier_language"][pages[i]] for i in lang])
    print(f"ink color on {len(rows)} pages: against the form clusters ARI {a_form:.3f}, against Currier's languages {a_lang:.3f}")
    return a_form, a_lang


WEB = ROOT / "web" / "site" / "data"


def write_web():
    """web/site/data/hands.json and the two pictures the hands page shows"""
    import json
    import shutil
    cl = read_tsv(OUT / "clusters.tsv")
    head = (OUT / "clusters.tsv").read_text(encoding="utf-8").splitlines()[0]
    stab = [(int(k), float(v)) for k, v in re.findall(r"(\d+): ([\d.]+) of", head)]
    hands = {r["page"]: r["hand_ours"] for r in read_tsv(OUT / "hands.tsv")}
    tp = {r["page"]: r for r in read_tsv(ROOT / "pages" / "text-pages.tsv")}
    groups = {}
    for h in ("A", "B"):
        ps = sorted((p for p, x in hands.items() if x == h), key=lambda p: (len(p), p))
        from collections import Counter
        groups[h] = {"pages": ps, "davis": dict(Counter(tp[p]["hand"] for p in ps)), "currier": dict(Counter(tp[p]["currier"] for p in ps))}
    prop = [r for r in read_tsv(OUT / "proposals.tsv") if r["letters"] == "all" and r["cut"] in ("2", "3")]
    contested = read_tsv(OUT / "contested.tsv")
    marks = read_tsv(OUT / "marks-measures.tsv")
    data = {"stability": stab, "hands": groups, "proposals": prop, "contested": contested, "marks": marks,
            "thin": len(read_tsv(OUT / "thin.tsv"))}
    WEB.mkdir(parents=True, exist_ok=True)
    (WEB / "hands.json").write_text(json.dumps(data, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    shutil.copyfile(OUT / "d-by-cluster.png", WEB / "hands-d.png")
    shutil.copyfile(OUT / "marks.png", WEB / "hands-marks.png")
    print(f"web/site/data/hands.json: {len(hands)} pages, {len(prop)} agreement rows, {len(contested)} contested")


def draw_letter(rng, slant, scale, stroke):
    """A made-up letter: an o-like loop of the given slant, size and stroke, as ink pixels."""
    ys, xs = [], []
    r0 = 10 * scale
    for t in np.linspace(0, 2 * math.pi, 400):
        y = r0 * 1.3 * math.cos(t)
        x = r0 * math.sin(t) + math.tan(math.radians(slant)) * y * -1
        for s in range(stroke):
            ys.append(int(round(y + 40)) + s)
            xs.append(int(round(x + 40 + rng.random())))
    a = np.unique(np.array([ys, xs]).T, axis=0)
    return a[:, 0], a[:, 1]


def self_test():
    fails = []

    def expect(name, ok):
        if not ok:
            fails.append(name)

    rng = np.random.default_rng(1)
    upright = [measure(*draw_letter(rng, 0, 1.0, 2), 40.0) for _ in range(20)]
    slanted = [measure(*draw_letter(rng, 25, 1.4, 4), 40.0) for _ in range(20)]
    su, ss = np.mean([v[2] for v in upright]), np.mean([v[2] for v in slanted])
    expect("an upright hand measures near 0 degrees of slant, a slanted one well to the right", abs(su) < 5 and ss > 15)
    expect("a larger hand measures taller against the same pitch", np.mean([v[0] for v in slanted]) > np.mean([v[0] for v in upright]) * 1.2)
    expect("a heavier pen measures a wider stroke", np.mean([v[3] for v in slanted]) > np.mean([v[3] for v in upright]))
    from scipy.cluster.hierarchy import fcluster, linkage
    X = np.array(upright + slanted)
    X = (X - X.mean(0)) / (X.std(0) + 1e-9)
    lab = fcluster(linkage(X, "ward"), 2, "maxclust")
    expect("two made-up hands cluster apart with no labels", len(set(lab[:20])) == 1 and len(set(lab[20:])) == 1 and lab[0] != lab[-1])
    expect("a stacked glyph counts as a sign of its own and changes no single letter's row", sign_of("c+t+h") == "c+t+h" and sign_of("c") == "c" and sign_of("g") is None)
    rows = [{"page": f"p{i}", "sign": "o", **{k: f"{x:.4f}" for k, x in zip(NAMES, v)}} for i, v in enumerate(upright + slanted)]
    pg, Z, _ = page_matrix(rows, ["o"])
    expect("pages become one standardized vector each", Z.shape == (40, len(NAMES)) and abs(Z.mean()) < 1e-6)
    expect("the agreement of a labeling with itself is 1 and with a shuffle near 0", ari([1, 1, 2, 2], ["a", "a", "b", "b"]) == 1.0)
    rgb = np.full((40, 40, 3), 200, np.uint8)
    rgb[10:30, 18:22] = 60
    mask, parch = ink_of(rgb)
    expect("the ink in a box is the dark stroke, not the parchment", mask.sum() == 80 and parch == 200)
    expect("a speck too small to measure is left out", measure(np.array([1, 2]), np.array([1, 2]), 40.0) is None)
    for f in fails:
        print("FAIL", f)
    print(f"self-test: {9 - len(fails)} of 9 passed")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--features", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--cluster", action="store_true")
    ap.add_argument("--marks", action="store_true")
    ap.add_argument("--ink", action="store_true")
    ap.add_argument("--web", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.features:
        write_features()
        return 0
    if a.web:
        write_web()
        return 0
    if a.ink:
        ink_colors()
        return 0
    if a.marks:
        marks_measure()
        return 0
    if a.cluster:
        write_cluster()
        return 0
    if a.check:
        return check()
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
