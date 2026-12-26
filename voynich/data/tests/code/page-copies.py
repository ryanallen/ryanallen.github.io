"""Keeps our own photo of each old-book page the site links to, where the library's own record says the photo is in the public domain or CC0.

    python voynich/tools/page-copies.py            fetch the pages not kept yet
    python voynich/tools/page-copies.py --check    every kept page still matches its checksum

Heidelberg, Munich (digitale-sammlungen.de) and e-codices each publish a IIIF record for every book, with its license in it. Books under any other
license are listed with the license and not copied. BY_HAND holds the books whose license was read on the library's own page in a browser. Photos are
saved as WebP, 1,400 pixels wide at most, which is still easy to read and about a quarter of the size. Writes web/site/data/copies/pages/*.webp and
evidence/page-copies.tsv.
"""
import hashlib, importlib, io, json, pathlib, re, sys, time, urllib.error
sys.path.insert(0, str(pathlib.Path(__file__).parent))
S = importlib.import_module("saved-copies")
ROOT = S.ROOT
TO, OUT = ROOT / "web/site/data/copies/pages", ROOT / "evidence/page-copies.tsv"
HEAD = ("address", "copy", "book", "library", "license", "day", "sha256")
FREE = ("publicdomain/mark/1.0", "publicdomain/zero/1.0")

MARK = "https://creativecommons.org/publicdomain/mark/1.0/"
KASSEL = "https://orka.bibliothek.uni-kassel.de/viewer/image/1719988100486/"
# address: (book, library, [(name, file in sources/latin-notes, page of it if it is a PDF)])
BY_HAND = {f"{KASSEL}{n}/": ("Kasseler Arzneibuch, 4° Ms. med. 10", "Kassel University Library", [(f"kassel-{n:03d}", f"k{n:03d}.jpg", 0)]) for n in (8, 15, 18, 28, 142)}
BY_HAND["https://digital.blb-karlsruhe.de/urn/urn:nbn:de:bsz:31-417836"] = ("Cod. Donaueschingen 787", "Baden State Library, Karlsruhe", [("karlsruhe-787-102r", "charm-books/don787/don787.pdf", 208), ("karlsruhe-787-108v", "charm-books/don787/don787.pdf", 221)])
BY_HAND["https://dhb.thulb.uni-jena.de/rsc/viewer/ufb_derivate_00014749/Chart-A-00980_00346.tif"] = ("Gothaer Arzneibuch, Chart. A 980", "Gotha Research Library", [("gotha-980-171v", "gotha-980-171v.jpg", 0)])
BY_HAND["https://digital.slub-dresden.de/werkansicht/dlf/6439/28"] = ("Sachsenspiegel, Mscr.Dresd.M.32, 10v", "SLUB Dresden", [("dresden-10v", "dresden10v.jpg", 0)])
BY_HAND["https://diglib.hab.de/mss/3-1-aug-2f/00062.jpg"] = ("Sachsenspiegel, Cod. Guelf. 3.1 Aug. 2°, 16v", "Herzog August Bibliothek, Wolfenbüttel", [("wolfenbuettel-16v", "wolf-16v.jpg", 0)])
BY_HAND["https://commons.wikimedia.org/wiki/File:CIM_I_410_(Oldenburg_Sachsenspiegel).pdf"] = ("Sachsenspiegel, CIM I 410", "Landesbibliothek Oldenburg", [(f"oldenburg-{leaf}", f"work/m/o{page}.jpg", 0) for leaf, page in (("16v", 34), ("18r", 37), ("73r", 147))])
BY_HAND["https://dl.ub.uni-freiburg.de/diglit/hs180/0308"] = ("Konrad von Megenberg, Buch der Natur, Hs. 180, 152v", "Freiburg University Library", [("freiburg-hs180-152v", "work/hs180-152v-3.jpg", 0)])
BY_HAND["https://digmanclass.universiteitleiden.nl/manuscripts/bpl-3103/"] = ("Herbal, BPL 3103, lower paragraphs", "Leiden University Libraries", [(f"leiden-3103-{leaf}", f"leiden-3103-{leaf}.jpg", 0) for leaf in ("14r", "40r")])
BY_HAND["https://upload.wikimedia.org/wikipedia/commons/5/5f/BLV_004_Fratris_Felicis_Fabri_Evagatorium_in_Terrae_Sanctae_Band_3.pdf"] = ("Felix Fabri, Evagatorium, vol. 3, p. 17", "Google Books via Wikimedia Commons", [("fabri-3-17", "work/fabri3.pdf", 20)])


def small(b):
    from PIL import Image
    a, out = Image.open(io.BytesIO(b)).convert("RGB"), io.BytesIO()
    if a.width > 1400:
        a = a.resize((1400, round(a.height * 1400 / a.width)), Image.LANCZOS)
    a.save(out, "WEBP", quality=35, method=6)
    return out.getvalue()


def on_disk(name, page):
    f = ROOT / "sources/latin-notes" / name
    if not page:
        return f.read_bytes()
    import pymupdf
    d = pymupdf.open(f)
    return d.extract_image(max(d[page - 1].get_images(), key=lambda i: i[2] * i[3])[0])["image"]


def where(u):
    """(address of the book's record, short name, page as the link gives it)"""
    if q := re.search(r"digi\.ub\.uni-heidelberg\.de/diglit/(\w+)/(\d{4})", u):
        return f"https://digi.ub.uni-heidelberg.de/diglit/iiif/{q[1]}/manifest.json", q[1], q[2]
    if q := re.search(r"digitale-sammlungen\.de/.*?(bsb\d{8})\?.*?page=([\d,]+)", u):
        return f"https://api.digitale-sammlungen.de/iiif/presentation/v2/{q[1]}/manifest", q[1], q[2]
    if q := re.search(r"e-codices\.(?:unifr\.)?ch/\w+/(?:list/one/|thumbs/|description/)?(\w+)/([\w-]+)(?:/(\w+))?", u):
        return f"https://www.e-codices.unifr.ch/metadata/iiif/{q[1]}-{q[2]}/manifest.json", f"{q[1]}-{q[2]}", q[3] or ""
    return None


def photos(m, short, page):
    """The image services of the pages the link means."""
    C = m["sequences"][0]["canvases"]
    at = lambda c: c["images"][0]["resource"]["service"]["@id"]
    if short.startswith("bsb"):
        want = [f"{short}_{int(n):05d}" for n in page.split(",")]
        return [(at(c), w[-5:]) for w in want for c in C if w in at(c)]
    if short.startswith("cpg"):
        return [(at(c), page) for c in C if re.search(rf"(?<!\d){page}(?!\d)", c["@id"].split("/")[-1] + " " + at(c).split("/")[-1])][:1]
    return [(at(c), page) for c in C if page and re.fullmatch(rf"(?:{page})", str(c.get("label", "")).strip())][:1]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    TO.mkdir(parents=True, exist_ok=True)
    have = [dict(zip(HEAD, t.split("\t"))) for t in OUT.read_text(encoding="utf-8").splitlines()[2:]] if OUT.exists() else []
    if "--check" in sys.argv:
        k = [r for r in have if r["copy"]]
        assert all(hashlib.sha256((ROOT / "web/site" / r["copy"]).read_bytes()).hexdigest() == r["sha256"] for r in k)
        print("every page matches:", len(k))
        return
    L, books = S.links(), {}
    rows = [r for r in have if r["address"] in L and (r["copy"] or r["license"])]
    done = {r["address"] for r in rows}
    def keep(row, name, b):
        f, b = TO / f"{name}.webp", small(b)
        f.write_bytes(b)
        rows.append({**row, "copy": f.relative_to(ROOT / "web/site").as_posix(), "day": time.strftime("%Y%m%d"), "sha256": hashlib.sha256(b).hexdigest()})

    for u, (book, library, files) in BY_HAND.items():
        if u in L and u not in done:
            for name, file, page in files:
                keep(dict(address=u, book=book, library=library, license=MARK), name, on_disk(file, page))
    for u in sorted(L):
        w = where(u)
        if not w or u in done:
            continue
        try:
            if w[0] not in books:
                books[w[0]] = json.loads(S.get(w[0]).read())
                time.sleep(1)
            m = books[w[0]]
            lic = str(m.get("license", ""))
            label = m.get("label")
            title = label if isinstance(label, str) else (label[0].get("@value", "") if isinstance(label, list) else str(label))
            row = dict(address=u, copy="", book=re.sub(r"\s+", " ", title)[:120], library={"b": "Bavarian State Library, Munich", "c": "Heidelberg University Library"}.get(w[1][0] if re.match(r"bsb|cpg", w[1]) else "", "e-codices"), license=lic, day="", sha256="")
            got = photos(m, w[1], w[2]) if any(f in lic for f in FREE) else []
            if any(f in lic for f in FREE) and not got:
                print("no page found", u)
            for n, (svc, name) in enumerate(got):
                try:
                    b = S.get(f"{svc}/full/1800,/0/default.jpg", 120).read()
                except urllib.error.HTTPError:
                    b = S.get(f"{svc}/full/full/0/default.jpg", 120).read()
                assert b[:2] == b"\xff\xd8", (u, b[:40])
                keep(row, f"{w[1]}-{name}", b)
                time.sleep(1)
            if not got:
                rows.append(row)
        except Exception as e:
            print("failed", u, repr(e)[:120])
    OUT.write_text("# written by tools/page-copies.py\n" + "\t".join(HEAD) + "\n" + "".join("\t".join(r[h] for h in HEAD) + "\n" for r in sorted(rows, key=lambda r: (r["address"], r["copy"]))), encoding="utf-8", newline="\n")
    print(sum(bool(r["copy"]) for r in rows), "pages kept,", sum(f.stat().st_size for f in TO.glob("*.webp")) // 1000, "KB; not free to copy:", sorted({r["book"][:50] + " | " + r["license"] for r in rows if r["license"] and not any(f in r["license"] for f in FREE)}))


if __name__ == "__main__":
    main()
