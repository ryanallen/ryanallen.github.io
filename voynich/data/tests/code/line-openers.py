"""Do the Voynich's lines open the way lines of old German verse do?

    python -X utf8 voynich/tools/line-openers.py FOLDER          FOLDER as in texts_all.py

A follow-up to line-rhyme.py and verse-syllables.py. A poem's line is a unit, so the word that opens a line is not just any word: German verse
opens lines with "und", "der", "daz" far more than its other words would give, and often opens two lines in a row with the same word. The
Voynich's lines are known to open with their own letters (Currier, 1976). Counted here, for every book, on lines of three words or more:
  same opener   how often two lines one after the other open with the same word, and the same with the page's lines in random order (20 times)
  opening gap   how far the first letters of line-opening words are from the first letters of all other words: half the sum of the
                differences in share, from 0 (the same) to 1 (nothing shared). And the same gap for a random word of each line, which is
                what the size of the sample alone gives.
  closing gap   the same for the last letter of the line's last word against the last letters of all other words.
  rare openers  how many line-opening words are written only once in the whole text, beside the same count for the middle word of each line.
                A poem opens lines with common words ("und", "der"). René Zandbergen wrote in 1998 that the Voynich's first word of a line
                is often a normal word with a letter added, so: of the openers never seen inside a line, how many are a word seen inside a
                line once their first letter is taken off, beside the same for middle words written only once.
Also counted: the cookbooks of the 1300s to 1500s typed out with their own lines by the University of Graz (sources/corpora/corema, CC BY 4.0),
because a book of recipes is the nearest thing to what the Voynich looks like.
And Roman poems (thelatinlibrary.com pages saved in FOLDER/ll) and Dante (the Old Italian treebank in FOLDER/ud), as verse in two more
languages; a group with no text on disk is left out.
Writes meaning/line-openers.tsv.
"""
import collections, importlib, pathlib, random, statistics, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
LR = importlib.import_module("line-rhyme")
ROOT = pathlib.Path(__file__).resolve().parents[1]


def gap(a, b):
    """Half the sum of the differences in share between two counts of letters."""
    na, nb = sum(a.values()) or 1, sum(b.values()) or 1
    return sum(abs(a[k] / na - b[k] / nb) for k in set(a) | set(b)) / 2


def measure(pages, r):
    L = [[l for l in p if len(l) >= 3] for p in pages]
    n = same = 0
    for p in L:
        for a, b in zip(p, p[1:]):
            n += 1
            same += tuple(a[0]) == tuple(b[0])
    mixed = []
    for _ in range(20):
        s = 0
        for p in L:
            q = [tuple(l[0]) for l in p]
            r.shuffle(q)
            s += sum(a == b for a, b in zip(q, q[1:]))
        mixed.append(s / max(1, n))
    out = {"pairs": n, "same": same / max(1, n), "same mixed": statistics.mean(mixed)}
    for name, pick, at in (("opening", 0, 0), ("closing", -1, -1)):
        edge, rest, rnd = collections.Counter(), collections.Counter(), []
        for p in L:
            for l in p:
                edge[l[pick][at]] += 1
                for k, w in enumerate(l):
                    if k != (pick if pick >= 0 else len(l) - 1):
                        rest[w[at]] += 1
        for _ in range(20):
            e2, r2 = collections.Counter(), collections.Counter()
            for p in L:
                for l in p:
                    j = r.randrange(len(l))
                    e2[l[j][at]] += 1
                    for k, w in enumerate(l):
                        if k != j:
                            r2[w[at]] += 1
            rnd.append(gap(e2, r2))
        out[name], out[name + " by luck"] = gap(edge, rest), statistics.mean(rnd)
    flat = [l for p in L for l in p]
    C = collections.Counter(tuple(w) for l in flat for w in l)
    inside = collections.Counter(tuple(w) for l in flat for w in l[1:])
    first, middle = [tuple(l[0]) for l in flat], [tuple(l[len(l) // 2]) for l in flat]
    out["openers once"] = sum(C[w] == 1 for w in first) / max(1, len(first))
    out["middles once"] = sum(C[w] == 1 for w in middle) / max(1, len(middle))
    new = [w for w in first if inside[w] == 0]
    once = [w for w in middle if C[w] == 1]
    out["openers never inside"] = len(new) / max(1, len(first))
    out["opener minus a letter"] = sum(len(w) > 1 and inside[w[1:]] > 0 for w in new) / max(1, len(new))
    out["middle minus a letter"] = sum(len(w) > 1 and inside[w[1:]] > 0 for w in once) / max(1, len(once))
    return out


def self_test():
    r = random.Random(1)
    words = [tuple(w) for w in "ab cd ef gh ij kl mn op".split()]
    verse = [[[("u", "n", "d")] + [r.choice(words) for _ in range(4)] for _ in range(30)] for _ in range(20)]
    prose = [[[r.choice(words) for _ in range(5)] for _ in range(30)] for _ in range(20)]
    v, p = measure(verse, r), measure(prose, r)
    add = [[[("x",) + r.choice(words)] + [r.choice(words) for _ in range(4)] for _ in range(30)] for _ in range(20)]
    a = measure(add, r)
    ok = a["openers never inside"] == 1 and a["opener minus a letter"] == 1 and v["same"] == 1 and v["opening"] > 0.9 and p["opening"] < 0.1 and abs(p["same"] - p["same mixed"]) < 0.03 and gap(collections.Counter("aab"), collections.Counter("aab")) == 0
    print("self-test", "pass" if ok else "FAIL", round(v["opening"], 2), round(p["opening"], 2), round(p["same"], 3))
    return ok


def main():
    if "--self-test" in sys.argv:
        sys.exit(0 if self_test() else 1)
    r = random.Random(7)
    rows = []
    M = importlib.import_module("middles")
    cook = [("German cookbook: " + k, "", [[ws for ws, _, _ in pg] for pg in v]) for k, v in M.cookbooks().items()]
    B = importlib.import_module("line-beat")
    folder = pathlib.Path(sys.argv[1])
    other = [(n, "", pg) for n, pg in B.roman(folder)] + [("Dante, Divine Comedy", "", B.dante(folder))]
    for name, part, pages in LR.books(sys.argv[1]) + cook + other:
        if sum(len(p) for p in pages) < 150:
            continue
        m = measure(pages, r)
        if m["pairs"] < 100:
            continue
        rows.append((name, part, m))
    out = ROOT / "meaning/line-openers.tsv"
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/line-openers.py\nbook\tpart\tpairs of lines\ttwo lines in a row open with the same word\tthe same with the lines mixed\topening gap\topening gap by luck\tclosing gap\tclosing gap by luck\topeners written only once\tmiddle words written only once\topeners never seen inside a line\tof those, a word once the first letter is off\tthe same for middle words written once\n")
        for name, part, m in rows:
            f.write(f"{name}\t{part}\t{m['pairs']}\t{m['same']:.3f}\t{m['same mixed']:.3f}\t{m['opening']:.3f}\t{m['opening by luck']:.3f}\t{m['closing']:.3f}\t{m['closing by luck']:.3f}\t{m['openers once']:.3f}\t{m['middles once']:.3f}\t{m['openers never inside']:.3f}\t{m['opener minus a letter']:.3f}\t{m['middle minus a letter']:.3f}\n")
    def med(sel, key):
        v = [m[key] for n, p, m in rows if sel(n)]
        return (statistics.median(v), min(v), max(v), len(v)) if v else ()
    for label, sel in (("Voynich (ZL)", lambda n: n == "Voynich"), ("German verse", lambda n: n.startswith("German, verse")), ("German not verse", lambda n: n.startswith("German, not verse")), ("German cookbooks", lambda n: n.startswith("German cookbook")), ("Roman poems and Dante", lambda n: n.startswith("Roman") or n.startswith("Dante")), ("fakes", lambda n: "fake" in n)):
        print(label, {k: tuple(round(x, 3) for x in med(sel, k)) for k in ("opening", "closing", "openers once", "middles once", "openers never inside", "opener minus a letter", "middle minus a letter")})


if __name__ == "__main__":
    main()
