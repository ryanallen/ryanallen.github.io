"""Packs our copies of sources that are free to share, for the site to host. Each zip holds the files as we downloaded them and a note saying where from.

    python voynich/tools/host-copies.py            pack what is new or changed
    python voynich/tools/host-copies.py --check    every packed file still matches its checksum

evidence/our-copies.tsv is kept by hand, one row a source. Only sources whose owner allows sharing go in it, with the license read at the owner's own
page or file. columns: name (the zip's), what, who, address, license, got (the day we downloaded it), files (paths or patterns from voynich/, spaces between).
Writes web/site/data/copies/NAME.zip and evidence/our-copies-files.tsv (every file, its size and SHA-256). A zip made twice from the same files is the same.
"""
import hashlib, pathlib, sys, zipfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT, LIST = ROOT / "web/site/data/copies", ROOT / "evidence/our-copies-files.tsv"
BIG = 50_000_000  # the site's host refuses files over 100 MB and warns from 50


def rows():
    T = [l.split("\t") for l in (ROOT / "evidence/our-copies.tsv").read_text(encoding="utf-8").splitlines() if l and l[0] != "#"]
    return [dict(zip(T[0], t)) for t in T[1:]]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    out, names = [], set()
    for r in rows():
        files = sorted({f for p in r["files"].split(" ") for f in ROOT.glob(p) if f.is_file()})
        assert files, (r["name"], "no files")
        top = pathlib.Path(*[a for a, b in zip(files[0].parent.parts, files[-1].parent.parts) if a == b])
        note = f"{r['what']}\nBy: {r['who']}\nFrom: {r['address']}\nLicense: {r['license']}\nDownloaded: {r['got']}\n\nThese are unchanged copies, kept in case the original goes away. Please use and credit the original.\n"
        at = OUT / f"{r['name']}.zip"
        names.add(at.name)
        parts = [("WHERE THIS IS FROM.txt", note.encode())] + [(f.relative_to(top).as_posix(), f.read_bytes()) for f in files]
        sums = [(r["name"], n, str(len(b)), hashlib.sha256(b).hexdigest()) for n, b in parts]
        out += sums
        if "--check" in sys.argv:
            with zipfile.ZipFile(at) as z:
                assert [(r["name"], i.filename, str(i.file_size), hashlib.sha256(z.read(i)).hexdigest()) for i in z.infolist()] == sums, at.name
            continue
        with zipfile.ZipFile(at, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for n, b in parts:
                i = zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0))
                i.compress_type, i.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
                z.writestr(i, b)
        size = at.stat().st_size
        assert size < BIG, (at.name, size)
        print(f"{at.name}: {len(files)} files, {size / 1e6:.1f} MB")
    if "--check" in sys.argv:
        print("every copy matches:", len(names))
        return
    for f in OUT.glob("*.zip"):
        if f.name not in names:
            f.unlink()
    LIST.write_text("# written by tools/host-copies.py\nname\tfile\tbytes\tsha256\n" + "".join("\t".join(q) + "\n" for q in out), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
