"""If the plant pages are an old plant book hidden in order, long entries should fall on long pages. Do they, for any plant book we have?

    python voynich/tools/plant-order.py

The Voynich: words on each development plant page, in the order of the book, and again with only the pages of the first writer. The books: letters
in each entry of Macer (Latin verse), the Alchemical Herbal (Latin), the Erbario (Italian, Penn LJS 419), the French
Circa instans (Dorveaux 1913, archive.org BIUSante_131702B) and the plants in Konrad of Megenberg (German, Pfeiffer 1861, archive.org b24880681). For every stretch of 15 and of 25
pages and every stretch of as many entries, how well the lengths rise and fall together; the best, against the pages in 500 random orders
(as in tools/recipes.py). Then the same for 40 made-up cases where the pages really are 40 entries of the book, each page's length off by a
random 0, 20, 40 or 60 percent, to see what the test can find. Writes meaning/plant-order.tsv.
"""
import collections, csv, importlib, math, pathlib, random, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np
import grid, recipes
import texts_all as T
ROOT = grid.ROOT


def erbario():
    n = collections.OrderedDict()
    with open(ROOT / "erbario/erbario-text.tsv", encoding="utf-8") as f:
        for q in csv.DictReader((l for l in f if l[0] != "#"), delimiter="\t"):
            if q["line"] != "label":
                n[q["of"]] = n.get(q["of"], 0) + sum(c.isalpha() for c in q["expansion"])
    return [v for v in n.values() if v]


def printed(name, first, last, heading):
    """Letters in each entry of a scanned edition, from the heading FIRST up to the heading LAST. Headings are lines that match HEADING."""
    n, on = [], False
    for l in (ROOT / f"sources/latin-notes/herbals/{name}.txt").read_text(encoding="utf-8").splitlines():
        l = " ".join(l.split())
        if re.search(heading, l) and sum(c.isalpha() for c in l) >= 4:
            on = l.startswith(first) or on
            if on and l.startswith(last):
                break
            n += [0] if on else []
        elif on:
            n[-1] += sum(c.isalpha() for c in l)
    return n


def windows(v, win):
    x = np.lib.stride_tricks.sliding_window_view(np.log(np.array(v, float)), win)
    x = x - x.mean(1, keepdims=True)
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)


def align(v, b, shuffles, seed, win):
    """The best match of any stretch of pages with any stretch of entries, the mean best in random orders, and how often luck does as well."""
    r, v, B = np.random.default_rng(seed), np.array(v, float), windows(b, win).T
    real = (windows(v, win) @ B).max()
    luck = [(windows(r.permutation(v), win) @ B).max() for _ in range(shuffles)]
    return real, float(np.mean(luck)), (sum(x >= real for x in luck) + 1) / (shuffles + 1)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    letters = lambda e: sum(c.isalpha() for c in str(e))
    books = {k: [letters(e) for e in v] for k, v in recipes.book_entries().items() if k != "ricette"} | {
        "erbario": erbario(),
        "circa instans, French": printed("BIUSante_131702B", "AMIDUM", "GLOSSAIRE", r"^[A-ZÀ-ÝŒ’' .-]{4,40}$"),
        "Megenberg, German": printed("b24880681", "VON DER WERMUOT", "VON DEN EDELN", r"^\W*[0-9IVXLClOoiSs]{0,4}[., ]*V[O0]N (DEM|DER|DEN|DEK)? ?[A-ZÄÖÜ]")}
    books = {k: [x for x in v if x] for k, v in books.items()}
    plants, hand = {}, {}
    with open(ROOT / "pages/holdout.tsv", encoding="utf-8") as f:
        for q in csv.DictReader((l for l in f if l[0] != "#"), delimiter="\t"):
            if q["section"] == "H" and q["set"] == "development":
                plants[q["page"]], hand[q["page"]] = 0, q["hand"]
    for l in T.copy("ZL"):
        if l["page"] in plants:
            plants[l["page"]] += len(l["w"])
    pages = {"all plant pages": [v for v in plants.values() if v], "plant pages by writer 1": [v for p, v in plants.items() if v and hand[p] == "1"]}
    rows = []
    for b, E in books.items():
        print(b, len(E), "entries, letters in the middle one", sorted(E)[len(E) // 2], "in all", sum(E))
        for win in (15, 25):
            for name, P in pages.items():
                best, luck, p = align(P, E, 500, 5, win)
                rows.append([name, str(len(P)), b, str(win), f"{best:.3f}", f"{luck:.3f}", f"{p:.3f}"])
            r = random.Random(3)
            for off in (0, .2, .4, .6):
                hit = 0
                for i in range(40):
                    at = r.randrange(len(E) - 39)
                    P = [max(1, x * math.exp(r.gauss(0, off))) for x in E[at:at + 40]]
                    hit += align(P, E, 60, i, win)[2] < .05
                rows.append([f"made up, lengths off by {off:.0%}", "40", b, str(win), "", "", f"found {hit} of 40"])
    (ROOT / "meaning/plant-order.tsv").write_text("# written by tools/plant-order.py\npages\thow_many\tbook\tstretch\tbest\tluck\tp\n" + "\n".join("\t".join(r) for r in rows) + "\n", encoding="utf-8", newline="\n")
    for r in rows:
        print("  ".join(x.ljust(26 if i == 0 else 10) for i, x in enumerate(r)))


if __name__ == "__main__":
    main()
