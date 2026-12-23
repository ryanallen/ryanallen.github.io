"""Is the Voynich filler, like lorem ipsum? Three tests beside meaning.py.

  lorem  text made the way a lorem ipsum generator makes it (words drawn at random from the standard passage, taken
         from Cicero, De finibus 1.10.32-33), cut to the Voynich's page sizes; meaning.py measures it with the rest
  copies does a word of four letters or more sit near a word one letter off (not the same word)? The 15 words before
         each, as written and with the words shuffled, in the first 20,000 such words
  tired  does the writer copy more toward the bottom of a page? For each development page of 60 words or more, first
         line left out, the share of words within one letter of one of the 15 words before them, bottom half minus top
         half. Halves have equal word counts and look back only inside themselves. The chance level flips the sign of
         each page's difference 20,000 times.

    python -I voynich/tools/filler.py          copies and tired, into meaning/filler.tsv
"""
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
SEED = 20261222
LOREM = """lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor incididunt ut labore et dolore
magna aliqua ut enim ad minim veniam quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat
duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla pariatur excepteur sint
occaecat cupidatat non proident sunt in culpa qui officia deserunt mollit anim id est laborum""".split()


def lorem(n, seed=SEED):
    rng = random.Random(seed)
    return [rng.choice(LOREM) for _ in range(n)]


def near(a, b):
    """Equal, or one letter added, dropped or changed."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:] or (len(a) == len(b) and a[i + 1:] == b[i + 1:])


def share(ws, back=15):
    return sum(any(near(w, v) for v in ws[max(0, i - back):i]) for i, w in enumerate(ws)) / len(ws)


def tired(pages, flips=20000, seed=SEED):
    diffs, tops, bots = [], [], []
    for p in pages:
        ws = [w for l in p[1:] for w in l]
        if len(ws) < 60:
            continue
        h = len(ws) // 2
        a, b = share(ws[:h]), share(ws[-h:])
        tops.append(a); bots.append(b); diffs.append(b - a)
    n = len(diffs); real = sum(diffs) / n; rng = random.Random(seed)
    hits = sum(abs(sum(d if rng.random() < .5 else -d for d in diffs) / n) >= abs(real) - 1e-12 for _ in range(flips))
    return n, sum(tops) / n, sum(bots) / n, (hits + 1) / (flips + 1), sum(d > 0 for d in diffs)


def copies(pages, back=15, seed=SEED):
    """Share of words of 4+ letters that are one letter off (not equal to) one of the 15 before them; as written, and shuffled."""
    ws = [w for p in pages for l in p for w in l if len(w) > 3][:20000]
    def sh(x):
        return sum(any(w != v and near(w, v) for v in x[max(0, i - back):i]) for i, w in enumerate(x)) / len(x)
    a = sh(ws); b = ws[:]; random.Random(seed).shuffle(b)
    return a, sh(b)


if __name__ == "__main__":
    import meaning
    rows = []
    for name, (kind, pages) in meaning.texts().items():
        long = sum(len(w) > 3 for p in pages for l in p for w in l)
        if long < 100:
            continue
        a, b = copies(pages)
        r = {"text": name, "kind": kind, "long_words": min(long, 20000), "near_copies": a, "shuffled": b}
        if kind != "made-up":
            n, top, bottom, p, up = tired(pages)
            r.update(pages=n, top=top, bottom=bottom, p=p)
        rows.append(r)
    meaning.write_tsv(ROOT / "meaning" / "filler.tsv", rows, ["text", "kind", "long_words", "near_copies", "shuffled", "pages", "top", "bottom", "p"])
    f = ROOT / "meaning" / "filler.tsv"
    f.write_text(f.read_text(encoding="utf-8").replace("tools/meaning.py --run", "tools/filler.py", 1), encoding="utf-8", newline="\n")
    for r in rows:
        print(r["text"][:44].ljust(44), r["long_words"], round(r["near_copies"], 3), round(r["shuffled"], 3))
