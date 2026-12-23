"""Do strings of magic words behave like Voynich text?

Pulls the runs of unknown names out of two magic books (the Ars Notoria and the
Sworn Book of Honorius, Joseph Peterson's texts at esotericarchives.com, kept in
sources/latin-notes/magic-words/), then measures them beside the Voynich development pages,
ordinary languages, and text people made up by hand, all at the same length.

    python tools/magic-words.py            measure, print and write meaning/magic-words.tsv
    python tools/magic-words.py --chart    also draw web/site/data/found-magic.jpg
    python tools/magic-words.py --words    print the runs that were kept
    python tools/magic-words.py --self-test
"""
import collections, html, math, random, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
SRC = ROOT / "sources" / "latin-notes" / "magic-words"
SEED, RUN, DRAWS = 408, 12, 40


def plain(s):
    s = unicodedata.normalize("NFD", s.lower().replace("æ", "ae").replace("œ", "oe").replace("ſ", "s"))
    return "".join(c for c in s if c.isalpha() and c.isascii())


def runs(text):
    """Runs of RUN or more single words with a comma or cross after each, mostly unknown elsewhere in the book."""
    t = re.sub(r"<[^>]*>", " ", re.sub(r"(?is)<(script|style).*?</\1>", " ", text))
    t = re.sub(r"\[[^\]]{0,40}\]|\d+", " ", html.unescape(t))
    t = re.sub(r"\s+", " ", t)
    pat = re.compile(r"(?:[^\W\d_][\w'’-]*\s*[,+;:†]\s*){%d,}" % RUN)
    spans = [m.span() for m in pat.finditer(t)]
    rest, last = [], 0
    for a, b in spans:
        rest.append(t[last:a]); last = b
    rest.append(t[last:])
    seen = collections.Counter(plain(w) for w in re.findall(r"[^\W\d_]+", " ".join(rest)))
    out = []
    for a, b in spans:
        ws = [w for w in (plain(x) for x in re.split(r"[\s,.+;:†]+", t[a:b])) if w]
        if len(ws) >= RUN and sum(seen[w] >= 3 for w in ws) / len(ws) < .25:
            out.append(ws)
    return out


def near(a, b):
    """One letter added, dropped or changed, or the same word."""
    if a == b: return True
    if abs(len(a) - len(b)) > 1: return False
    if len(a) > len(b): a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]: i += 1
    return a[i + 1:] == b[i + 1:] if len(a) == len(b) else a[i:] == b[i + 1:]


def entropy(c):
    n = sum(c.values())
    return -sum(v / n * math.log2(v / n) for v in c.values())


def measure(lines, rng):
    ws = [w for l in lines for w in l]
    pairs = collections.Counter(p for w in ws for p in zip(" " + w, w + " "))
    first = collections.Counter()
    for (a, _), n in pairs.items(): first[a] += n
    adj = [(a, b) for l in lines for a, b in zip(l, l[1:]) if min(len(a), len(b)) > 3]
    hit = sum(near(a, b) for a, b in adj) / max(1, len(adj))
    long = [w for w in ws if len(w) > 3]
    chance = sum(near(*rng.sample(long, 2)) for _ in range(4000)) / 4000
    best = collections.Counter()
    for (a, _), n in pairs.items(): best[a] = max(best[a], n)
    return {"guessed right": 100 * sum(best.values()) / sum(pairs.values()), "next letter": entropy(pairs) - entropy(first), "last letter": entropy(collections.Counter(w[-1] for w in ws)),
            "different words": len(set(ws)) / len(ws), "length": sum(map(len, ws)) / len(ws),
            "near repeats": 100 * hit, "by chance": 100 * chance}


def sample(lines, n, rng):
    """About n words from whole lines, starting at a random place."""
    i, out, k = rng.randrange(len(lines)), [], 0
    while k < n:
        l = lines[i % len(lines)][:n - k]
        out.append(l); k += len(l); i += 1
    return out


def groups():
    import meaning
    out, both = {}, []
    for f in ("notoria.htm", "juratus.htm"):
        raw = (SRC / f).read_bytes()
        try: t = raw.decode("utf-8")
        except UnicodeDecodeError: t = raw.decode("cp1252", "replace")
        for r in runs(t):
            if not any(len(set(r) & set(o)) > len(set(r)) / 2 for o in both): both.append(r)
    out["Magic words, both books"] = both
    made = []
    for name, (kind, pages) in meaning.texts().items():
        lines = [[w for w in l if w] for p in pages for l in p if l]
        if kind == "made-up": made += lines
        elif kind in ("voynich", "language") or "self-citation" in name: out[name] = lines
    out["Made up by hand, all volunteers"] = made
    return out


def main():
    g = groups()
    if "--words" in sys.argv:
        for k in list(g)[:1]:
            print(f"\n{k}: {len(g[k])} runs, {sum(map(len, g[k]))} words")
            for r in g[k]: print("  ", " ".join(r))
        return
    n = min(1500, *(sum(map(len, v)) for v in g.values()))
    print(f"{n} words from each, average of {DRAWS} samples\n")
    rows = []
    for k, lines in g.items():
        rng = random.Random(SEED)
        ms = [measure(sample(lines, n, rng), rng) for _ in range(DRAWS)]
        rows.append((k, {m: sum(x[m] for x in ms) / DRAWS for m in ms[0]}))
    if "--chart" in sys.argv: chart(rows)
    (ROOT / "meaning/magic-words.tsv").write_text("# written by tools/magic-words.py\ntext\twords\t" + "\t".join(c.replace(" ", "_") for c in rows[0][1]) + "\n" + "".join(f"{k}\t{n}\t" + "\t".join(f"{x:.2f}" for x in r.values()) + "\n" for k, r in rows), encoding="utf-8", newline="\n")
    cols = list(rows[0][1])
    print("text".ljust(44) + "".join(c.rjust(17) for c in cols))
    for k, r in rows: print(k[:43].ljust(44) + "".join(f"{r[c]:17.2f}" for c in cols))


def chart(rows):
    from PIL import Image, ImageDraw, ImageFont
    names = {"Magic words, both books": "Made-up holy names", "Voynich (development pages)": "The Voynich", "latin-macer": "Latin",
             "italian-erbario": "Italian", "german-guter-spise": "German", "french-menagier": "French", "arabic-quran": "Arabic"}
    data = sorted(((r["guessed right"], names[k]) for k, r in rows if k in names), reverse=True)
    f = lambda n, s: ImageFont.truetype("C:/Windows/Fonts/" + n + ".ttf", s)
    W, H, x0, x1, top, step = 1600, 1145, 560, 1500, 300, 96
    im = Image.new("RGB", (W * 2, H * 2), "#1a1a17"); d = ImageDraw.Draw(im)
    t = lambda x, y, s, ft, c, a="ls": d.text((x * 2, y * 2), s, font=ft, fill=c, anchor=a)
    t(60, 96, "Can you guess the next letter?", f("georgia", 112), "#faf6ec")
    t(60, 152, "I show you a letter and you guess the one after it. This is how often you’d be right.", f("segoeui", 62), "#c3c2b7")
    t(60, 192, "The Voynich is easy. The made-up holy names are about as hard as a real language.", f("segoeui", 62), "#c3c2b7")
    for i, (v, n) in enumerate(data):
        y, own = top + i * step, n in ("The Voynich", "Made-up holy names")
        c = "#e0703f" if n == "The Voynich" else "#3987e5" if own else "#77756c"
        t(x0 - 36, y, n, f("seguisb" if own else "segoeui", 68), "#faf6ec" if own else "#c3c2b7", "rm")
        d.rounded_rectangle((x0 * 2, (y - 22) * 2, (x0 + v / 60 * (x1 - x0)) * 2, (y + 22) * 2), 8, fill=c, corners=(False, True, True, False))
        t(x0 + v / 60 * (x1 - x0) + 16, y, f"{v:.0f}%", f("seguisb" if own else "segoeui", 60), "#faf6ec" if own else "#c3c2b7", "lm")
    t(60, 1096, "You always guess the letter that usually comes next. Measured on 1,500 words at a time.", f("segoeui", 50), "#a5a397")
    im.resize((W, H), Image.LANCZOS).save(ROOT / "web/site/data/found-magic.jpg", quality=92)


def self_test():
    assert near("chol", "chor") and near("chol", "chols") and near("a", "a") and not near("chol", "daiin") and not near("abcd", "badc")
    names = "Hely, Semat, Azatan, Honiel, Sichut, Tamel, Lamen, Kasar, Moloch, Zadar, Ramathel, Orion, "
    assert runs("the good man and the king. " * 5 + names + "the end") == [[plain(x) for x in names.split(", ") if x]]
    assert not runs("the man and king and queen. " * 5 + "the, man, and, king, and, queen, the, man, and, king, and, queen, end")
    assert abs(entropy(collections.Counter("ab")) - 1) < 1e-9
    print("self-test passed")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    self_test() if "--self-test" in sys.argv else main()
