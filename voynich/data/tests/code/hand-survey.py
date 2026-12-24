"""A logged survey of handwriting like the note on the Voynich's last page (f116v), so no book is looked at twice or missed.

    python -X utf8 voynich/tools/hand-survey.py --queue            every 15th-century book in the Heidelberg descriptions on disk, nearest region first
    python -X utf8 voynich/tools/hand-survey.py --fetch 12         download one page of writing for the next 12 books not yet looked at, and draw a sheet of strips
    python -X utf8 voynich/tools/hand-survey.py --judge cpg647 l=flag b=flag s=8 d=closed h=tail apart=yes verdict="closest so far" who="René Zandbergen 2016"
    python -X utf8 voynich/tools/hand-survey.py --show             the table so far

The table is scribes/note-hand-survey.tsv, one row a book. What is judged, by eye, on one page: l and b (flag = a closed triangle on top,
loop = a round loop, plain), the last s of a word (8, or another shape), d (open = an open curl leaning back as in the note, closed = a
closed double loop), h (tail below the line or not), and whether the letters stand apart. A row with no verdict has not been looked at.
The descriptions are Heidelberg University Library's catalogue PDFs as text, in sources/latin-notes/hands/kat; pages go to
sources/latin-notes/hands/BOOK/ (git-ignored). Heidelberg's pictures: https://digi.ub.uni-heidelberg.de/diglit/iiif/BOOK/manifest.json
"""
import csv, datetime, json, pathlib, re, socket, subprocess, sys, urllib.request
socket.setdefaulttimeout(45)  # a download that hangs gives up, so one stuck page cannot stop a whole batch

ROOT = pathlib.Path(__file__).resolve().parents[1]
KAT = ROOT / "sources/latin-notes/hands/kat"
HANDS = ROOT / "sources/latin-notes/hands"
TABLE = ROOT / "scribes/note-hand-survey.tsv"
COLS = ["book", "what it is", "in verse", "place", "date", "spelling (dialect)", "script, per the catalogue", "who named it", "page looked at", "l", "b", "last s", "d", "h",
        "letters apart", "verdict", "looked", "notes"]
# nearest first: the prayer book with the note's l, b and s is from the northern Upper Rhine, spelled südrheinfränkisch
NEAR = ["südrheinfränk", "oberrhein", "elsass", "elsäss", "basel", "niederalemann", "alemann", "bodensee", "schweiz", "schwäb", "schwab", "rheinfränk",
        "ostfränk", "nordbair", "bair", "bayern", "österreich", "tirol", "böhm", "mitteldeutsch"]


def rows():
    if not TABLE.exists():
        return {}
    with open(TABLE, encoding="utf-8", newline="") as f:
        return {r["book"]: r for r in csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t")}


def save(R):
    with open(TABLE, "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/hand-survey.py; judged by eye on one page a book\n")
        w = csv.DictWriter(f, COLS, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for r in R.values():
            w.writerow({c: r.get(c, "") for c in COLS})


def described():
    """Each Heidelberg description on disk: (book, place, date, dialect, script)."""
    for f in sorted(KAT.glob("cpg*.txt")):
        t = f.read_text(encoding="utf-8", errors="replace")
        head = next((l.strip() for l in t.splitlines()[:14] if re.search(r"Bll?\.", l) and "·" in l), "")
        parts = [p.strip() for p in head.split("·")]
        place, date = (parts[-2], parts[-1]) if len(parts) >= 5 else ("", head[-40:])
        ss = re.search(r"Schreibsprachen?:\s*([^\n.]{0,80})", t)
        sc = re.search(r"((?:Bastarda|Kursive|Textura|Buchkursive|Kanzlei|Kurrent)[^.\n]{0,70})", t)
        yield f.stem, place, date, ss[1].strip() if ss else "", sc[1].strip() if sc else ""


def what(book):
    """The catalogue's title for the book, and whether its text is verse: the description says the lines are set out as verse."""
    f = KAT / f"{book}.txt"
    if not f.exists():
        return "", ""
    t = f.read_text(encoding="utf-8", errors="replace")
    lines = [l.strip() for l in t.splitlines() if l.strip()]
    title = lines[1] if len(lines) > 1 else ""
    verse = bool(re.search(r"Verse? abgesetzt|abgesetzte Verse|versweise|Reimpaar|Strophen|strophisch|Verse nicht abgesetzt", t))
    return title[:90], "yes" if verse else "no"


def is15(date):
    return bool(re.search(r"\b1[34]\d\d|15\. ?Jh|Viertel 15|Hälfte 15|H\. 15|um 14|14\. ?Jh|Viertel 14|Hälfte 14", date)) and not re.search(r"\b1[5-9]\d\d", date[:12])


def near(r):
    s = (r["place"] + " " + r["spelling (dialect)"]).lower()
    return next((i for i, k in enumerate(NEAR) if k in s), len(NEAR))


def queue():
    R = rows()
    for book, place, date, ss, sc in described():
        if is15(date) and book not in R:
            R[book] = {"book": book, "place": place, "date": date, "spelling (dialect)": ss, "script, per the catalogue": sc}
    for r in R.values():
        r["what it is"], r["in verse"] = what(r["book"])
    save(R)
    todo = [r for r in R.values() if not r.get("verdict")]
    print(len(R), "books in the table,", len(todo), "not looked at yet")


def page(book):
    """One page with writing on it, from about a third of the way in: (label, path)."""
    import numpy as np
    from PIL import Image
    d = HANDS / book
    d.mkdir(parents=True, exist_ok=True)
    got = sorted(d.glob("*.jpg"))
    if got:
        return got[0].stem, got[0]
    m = json.load(urllib.request.urlopen(f"https://digi.ub.uni-heidelberg.de/diglit/iiif/{book}/manifest.json", timeout=60))
    C = m["sequences"][0]["canvases"]
    for i in [len(C) // 3 + k for k in range(0, 12, 2)]:
        c = C[min(i, len(C) - 1)]
        p = d / (re.sub(r"[^0-9a-zA-Z]", "", c["label"]) + ".jpg")
        urllib.request.urlretrieve(c["images"][0]["resource"]["service"]["@id"] + "/full/full/0/default.jpg", p)
        g = np.asarray(Image.open(p).convert("L"), float)
        h, w = g.shape
        mid = g[int(h * .25):int(h * .75), int(w * .2):int(w * .8)]
        if (mid < mid.mean() - 45).mean() > 0.04:  # enough dark ink in the middle to be a page of writing
            return c["label"], p
        p.unlink()
    return None, None


def fetch(n, out):
    from PIL import Image, ImageDraw, ImageFont
    R = rows()
    todo = sorted((r for r in R.values() if not r.get("verdict") and not r.get("page looked at")), key=lambda r: (near(r), r["book"]))[:n]
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 20)
    tiles = []
    for r in todo:
        try:
            label, p = page(r["book"])
        except Exception as e:
            label, p = None, None
            r["notes"] = f"no page: {e}"[:80]
        if not p:
            r["page looked at"] = "none found"
            continue
        r["page looked at"] = label
        im = Image.open(p).convert("RGB")
        w, h = im.size
        cw = int(w * 0.32)  # narrow, so a letter is tall enough to judge: at half the page a d was a few pixels and was misjudged
        c = im.crop((int(w * .34), int(h * .40), int(w * .34) + cw, int(h * .40) + int(cw * .34)))
        c = c.resize((1100, round(c.height * 1100 / c.width)), Image.LANCZOS)
        d = ImageDraw.Draw(c)
        d.rectangle([0, 0, 1100, 26], fill=(0, 0, 0))
        d.text((4, 2), f"{r['book']}  {r['place']}  {r['date']}  {r['spelling (dialect)']}"[:100], font=font, fill=(255, 255, 0))
        tiles.append(c)
    save(R)
    for k in range(0, len(tiles), 4):
        part = tiles[k:k + 4]
        o = Image.new("RGB", (1100, sum(t.height for t in part)))
        y = 0
        for t in part:
            o.paste(t, (0, y))
            y += t.height
        o.save(f"{out}/hand-sheet-{k // 4}.png")
        print(f"{out}/hand-sheet-{k // 4}.png", [t for t in [r["book"] for r in todo]][k:k + 4])


def judge(book, pairs):
    R = rows()
    r = R.setdefault(book, {"book": book})
    key = {"l": "l", "b": "b", "s": "last s", "d": "d", "h": "h", "apart": "letters apart", "verdict": "verdict", "who": "who named it", "notes": "notes",
           "place": "place", "date": "date", "page": "page looked at", "dialect": "spelling (dialect)", "script": "script, per the catalogue"}
    for p in pairs:
        k, _, v = p.partition("=")
        r[key[k]] = v
    now = subprocess.run(["date", "+%-d %B %Y, %-I:%M%p"], capture_output=True, text=True).stdout.strip()  # the clock, never a guess
    r["looked"] = now or datetime.datetime.now().strftime("%d %B %Y")
    save(R)
    print(book, {c: r.get(c, "") for c in COLS[7:14]})


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = sys.argv[1:]
    if "--queue" in a:
        queue()
    elif "--fetch" in a:
        fetch(int(a[a.index("--fetch") + 1]), a[a.index("--out") + 1] if "--out" in a else ".")
    elif "--judge" in a:
        i = a.index("--judge")
        judge(a[i + 1], a[i + 2:])
    else:
        R = rows()
        done = [r for r in R.values() if r.get("verdict")]
        print(len(R), "books,", len(done), "looked at")
        for r in done:
            print(" ", r["book"], "|", r.get("place", ""), "|", r.get("date", ""), "|", " ".join(f"{c}={r.get(c, '')}" for c in COLS[7:13]), "|", r.get("verdict", ""))


if __name__ == "__main__":
    main()
