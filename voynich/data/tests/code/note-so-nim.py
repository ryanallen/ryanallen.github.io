"""Check which openings introduce 'so nim' in the Graz recipe collection."""
from collections import defaultdict
import csv
from pathlib import Path
import random
import re
import unicodedata
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
TAKE = re.compile(r"n[iy]m(?:m|e)?")
WANT = re.compile(r"[wv][ijy]l[td](?:u|du|tu)")


def words(segment):
    chunks = []
    def visit(el):
        tag = el.tag.split("}")[-1]
        if tag in {"note", "del", "fw", "figDesc", "desc", "am"}:
            return
        if tag in {"lb", "pb", "seg"} and el.get("break") != "no":
            chunks.append(" ")
        chunks.append(el.text or "")
        for child in el:
            visit(child)
            chunks.append(child.tail or "")
        if tag == "seg":
            chunks.append(" ")
    visit(segment)
    spelling = unicodedata.normalize("NFKD", "".join(chunks).casefold())
    return re.findall("[a-z]+", "".join(c for c in spelling if not unicodedata.combining(c)))


def opening(w):
    at = next((i for i, word in enumerate(w[:20]) if TAKE.fullmatch(word)), None)
    if at is None:
        return
    so = at > 0 and w[at-1] == "so"
    intro = w[:at-int(so)]
    want = any(WANT.fullmatch(word) or
               (i+1 < len(intro) and intro[i+1] == "du" and re.fullmatch("[wv][ijy]lt", word))
               for i, word in enumerate(intro[:3]))
    return want, so, at


def recipes():
    for path in sorted((ROOT / "sources/corpora/corema").rglob("*.xml")):
        body = ET.parse(path).find(".//{*}body")
        for n, seg in enumerate(body.findall("./{*}ab/{*}seg"), 1):
            w = words(seg)
            lead = opening(w)
            if lead is None:
                continue
            want, so, i = lead
            heads = [words(h) for h in seg.iter() if h.get("type") in {"heading", "heding", "headin"}
                     or h.get("style") == "heading"]
            head = any(h and w[:len(h)] == h and len(h) <= i-int(so) for h in heads)
            yield path.stem, n, int(want), int(so), int(head), i-int(so), " ".join(w[:i+4])


def measure(name, data, label, match=False):
    by_file = defaultdict(list)
    for row in data:
        by_file[row[0], row[5] if match else 0].append(row)
    if match:
        by_file = {k: g for k, g in by_file.items() if len({r[label] for r in g}) == 2}
        data = [r for g in by_file.values() for r in g]
    rng = random.Random(name)
    total = sum(r[label] for r in data)
    hits = sum(r[label]*r[3] for r in data)
    all_so = sum(r[3] for r in data)
    trials = [0]*100
    for group in by_file.values():
        values = [r[3] for r in group]
        count = sum(r[label] for r in group)
        for i in range(len(trials)):
            trials[i] += sum(rng.sample(values, count))
    return [name, total, hits, len(data)-total, all_so-hits, min(trials), max(trials)]


if __name__ == "__main__":
    assert opening("wiltu das machen so nym".split()) == (True, True, 4)
    assert opening("wilt du das nimm".split()) == (True, False, 3)
    assert opening("wjltu machen so nym".split()) == (True, True, 3)
    assert opening("so nim etwas".split()) == (False, True, 1)
    assert opening(["a"]*20 + ["nim"]) is None
    details = list(recipes())
    rows = [measure("If you want", details, 2),
            measure("If you want, same position", details, 2, True),
            measure("Marked heading", details, 4),
            measure("Marked heading, same position", details, 4, True)]
    print("Files with the instruction:", len({r[0] for r in details}))
    for row in rows:
        print(*row)
    for name, head, data in [
        ("note-so-nim", "opening total so others other_so low high", rows),
        ("note-so-nim-lines", "file segment want so heading before words", details),
    ]:
        with (ROOT / "meaning" / (name+".tsv")).open("w", encoding="utf8", newline="") as out:
            writer = csv.writer(out, delimiter="\t", lineterminator="\n")
            writer.writerow(head.split())
            writer.writerows(data)
