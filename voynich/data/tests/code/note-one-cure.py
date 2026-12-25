"""Look on either side of balsam for words from the first line of the last page."""
import csv
import html
import pathlib
import random
import re
import unicodedata
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCES = ROOT / "sources/corpora"
WORD = re.compile(r'<tok_anno\b[^>]*?\butf="([^"]*)"')
TIGER = re.compile(r'<t\b[^>]*?\bword="([^"]*)"')
BALM = re.compile(r"(?:opo)?[bp]al[sz](?:a|e|o|u)[mn][a-z]*")
OTHER = {
    "liver": re.compile(r"[a-z]*le[bpv]er[a-z]*"),
    "worms": re.compile(r"[a-z]*[wv][uo]rm[a-z]*"),
    "vermin": re.compile(r"[uv]n(?:ge|g|t|c|tz|cz)?[czs][ie]+[fv]er[a-z]*"),
}


def words(path, collection):
    if collection == "CoReMA":
        body = ET.parse(path).find(".//{*}body")
        for parent in body.iter():
            for el in parent:
                tag = el.tag.split("}")[-1]
                if tag in {"note", "del", "fw", "figDesc", "desc", "am"}:
                    tail = el.tail
                    el.clear()
                    el.tail = tail
                elif tag in {"lb", "pb", "seg"} and el.get("break") != "no":
                    el.text = " " + (el.text or "")
        text = "".join(body.itertext())
    else:
        pattern = TIGER if path.parent.name == "ref-up" else WORD
        text = " ".join(pattern.findall(path.read_text(encoding="utf8")))
    text = unicodedata.normalize("NFKD", html.unescape(text).lower().replace("ß", "ss"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.findall("[a-z]+", text)


def report(collection, path):
    book = words(path, collection)
    assert book, path
    at = [i for i, w in enumerate(book) if BALM.fullmatch(w)]
    rng = random.Random(path.name)
    rows = []
    for name, pattern in OTHER.items():
        places = {j for j, w in enumerate(book) if pattern.fullmatch(w)}
        if not at and not places:
            continue
        def hits(balsam, other):
            return [j for i in balsam for j in range(i-20, i+21) if j != i and j in other]
        # Draw distinct positions for both sets. The words in the remaining places cannot affect the count.
        assert not (places & set(at))
        mixed = 0
        if at and places:
            for _ in range(100):
                draw = rng.sample(range(len(book)), len(at)+len(places))
                mixed += len(hits(draw[:len(at)], set(draw[len(at):])))
        found = hits(at, places)
        for j in found:
            print(path.stem, name, " ".join(book[max(j-23,0):j+24]))
        rows.append((collection, path.stem, name, len(at), len(places), len(found), mixed))
    return rows


if __name__ == "__main__":
    assert all(BALM.fullmatch(w) for w in ("palsen", "balsams", "balsem", "opobalsamum"))
    assert all(OTHER[n].fullmatch(w) for n,w in zip(OTHER, ("pocksleber", "wurme", "vntzifer")))
    table = []
    for name, folder in [("CoReMA", "corema"), ("ReM", "rem"), ("ReF", "ref/ReF-v1.0.2")]:
        files = sorted((SOURCES / folder).rglob("*.xml"))
        if name == "ReM":
            complete = []
            for path in files:
                with path.open("rb") as stream:
                    stream.seek(-140, 2)
                    if b"</text>" in stream.read():
                        complete.append(path)
                    else:
                        print("Incomplete file:", path.name)
            files = complete
        results = [r for path in files for r in report(name, path)]
        for kind in OTHER:
            rows = [r for r in results if r[2] == kind]
            books = {r[1]: r[3] for r in results}
            table.append([name, len(files), kind, sum(books.values()), sum(r[4] for r in rows),
                          sum(r[5] for r in rows), sum(r[6] for r in rows)])
    with (ROOT / "meaning/note-one-cure.tsv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow("source files term balsam other pairs mixed".split())
        writer.writerows(table)
    for row in table:
        print(*row)
