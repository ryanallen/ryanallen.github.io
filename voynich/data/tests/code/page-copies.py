"""Keeps our own photo of each old-book page the site links to, where the library's own record says the photo is in the public domain or CC0.

    python voynich/tools/page-copies.py            fetch the pages not kept yet
    python voynich/tools/page-copies.py --check    every kept page still matches its checksum

Heidelberg, Munich (digitale-sammlungen.de) and e-codices each publish a IIIF record for every book, with its license in it. Books under any other
license are listed with the license and not copied. Photos are 1,800 pixels wide, or the full size when smaller. Writes web/site/data/copies/pages/*.jpg
and evidence/page-copies.tsv.
"""
import hashlib, importlib, json, pathlib, re, sys, time, urllib.error
sys.path.insert(0, str(pathlib.Path(__file__).parent))
S = importlib.import_module("saved-copies")
ROOT = S.ROOT
TO, OUT = ROOT / "web/site/data/copies/pages", ROOT / "evidence/page-copies.tsv"
HEAD = ("address", "copy", "book", "library", "license", "day", "sha256")
FREE = ("publicdomain/mark/1.0", "publicdomain/zero/1.0")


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
                f = TO / f"{w[1]}-{name}.jpg"
                f.write_bytes(b)
                rows.append({**row, "copy": f.relative_to(ROOT / "web/site").as_posix(), "day": time.strftime("%Y%m%d"), "sha256": hashlib.sha256(b).hexdigest()})
                time.sleep(1)
            if not got:
                rows.append(row)
        except Exception as e:
            print("failed", u, repr(e)[:120])
    OUT.write_text("# written by tools/page-copies.py\n" + "\t".join(HEAD) + "\n" + "".join("\t".join(r[h] for h in HEAD) + "\n" for r in sorted(rows, key=lambda r: (r["address"], r["copy"]))), encoding="utf-8", newline="\n")
    print(sum(bool(r["copy"]) for r in rows), "pages kept,", sum(f.stat().st_size for f in TO.glob("*.jpg")) // 1000, "KB; not free to copy:", sorted({r["book"][:50] + " | " + r["license"] for r in rows if r["license"] and not any(f in r["license"] for f in FREE)}))


if __name__ == "__main__":
    main()
