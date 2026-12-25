"""Compare the same entries in the Graz collection with and without their headings.

    python tools/recipe-lines.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import random
import statistics

nim = importlib.import_module("note-so-nim")
usual = importlib.import_module("usual-line")


def split(seg):
    words = nim.words(seg)
    for h in seg.iter():
        if h.get("type") not in {"heading", "heding", "headin"} and h.get("style") != "heading":
            continue
        title = nim.words(h)
        if title and words[:len(title)] == title:
            break
    else:
        return
    # Work on this in-memory element only. Keep a word split between lines on its first line.
    for el in seg.iter():
        if el.tag.endswith("}lb"):
            marker = " splitword " if el.get("break") == "no" else " linebreak "
            el.tail = marker + (el.tail or "")
    lines = []
    text = " ".join(nim.words(seg)).replace(" splitword ", " linebreak splitword ")
    for line in text.split("linebreak"):
        part = line.split()
        if part and part[0] == "splitword":
            if len(part) < 2 or not lines:
                return
            lines[-1][-1] += part[1]
            part = part[2:]
        if part:
            lines.append(part)
    if [w for line in lines for w in line] != words:
        return
    left = len(title)
    body = []
    for line in lines:
        if left < len(line):
            body.append(line[left:])
        left = max(0, left-len(line))
    assert [w for line in body for w in line] == words[len(title):]
    if len(body) >= 3:
        return lines, body


def recipes(path):
    root = nim.ET.parse(path)
    body = root.find(".//{*}body")
    entries = set(body.findall("./{*}ab/{*}seg"))
    pages = defaultdict(list)
    number = 0
    for seg in body.iter():
        if seg.tag.endswith("}pb"):
            number += 1
        if seg not in entries:
            continue
        # An entry can start with a page break or straddle one. Exclude the latter.
        pb = seg.findall(".//{*}pb")
        if len(pb) > 1:
            continue
        if pb:
            pb[0].tail = " startpage " + (pb[0].tail or "")
            begins = nim.words(seg)[:1] == ["startpage"]
            pb[0].tail = pb[0].tail[len(" startpage "):]
            if not begins:
                continue
        key = number + len(pb)
        if key and (pair := split(seg)):
            pages[key].append(pair)
    return list(pages.values())


def main():
    example = nim.ET.fromstring('<seg xmlns="urn:example"><hi type="heading">a</hi> b<lb/>c<lb/>d</seg>')
    assert split(example) == ([["a", "b"], ["c"], ["d"]], [["b"], ["c"], ["d"]])
    rows = []
    for path in sorted((nim.ROOT / "sources/corpora/corema").glob("*.xml")):
        entries = recipes(path)
        size = sum(map(len, entries))
        if size < 10 or len(entries) < 3:
            continue
        for strip, label in enumerate(("With heading", "Without heading")):
            for skip in (0, 1):
                pages = [[item[strip][skip:] for item in page] for page in entries]
                n, _, score = usual.order.scores(usual.order.count(pages))
                row = [path.stem.upper(), size, len(entries), label, "Yes" if skip else "No", n, score]
                if not n:
                    rows.append(row + ["", "", "", ""])
                    continue
                actual, draw = usual.prepare(pages)
                assert actual == (n, score)
                rng = random.Random(str(row[:5]))
                values = [100*h/k for k, h in (draw(rng, False) for _ in range(50)) if k]
                rows.append(row + [f"{100*score/n:.3f}", f"{min(values):.3f}", f"{statistics.mean(values):.3f}",
                                   f"{max(values):.3f}"])
    with (nim.ROOT / "meaning/recipe-lines.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow("book entries pages version skip pairs points percent low mean high".split())
        writer.writerows(rows)
    print(len(rows)//4, sum(r[1] for r in rows[::4]))
    for i in range(4):
        values = [float(r[7]) for r in rows[i::4] if r[7]]
        print(rows[i][3:5], len(values), min(values), statistics.median(values), max(values))


if __name__ == "__main__":
    main()
