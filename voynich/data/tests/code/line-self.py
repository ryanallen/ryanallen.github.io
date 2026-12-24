"""Three counts people on the old mailing list asked for and nobody ran.

    python voynich/tools/line-self.py FOLDER          FOLDER as in texts_all.py

1. Is a line more like itself than like the next line? (Nick Pelling, 18 December 2003.) For two lines one after the other on a page, six words
   or more each, first and last word left out: how alike the letters of the first half of a line are to the letters of its own second half,
   against the second half of the next line (cosine of the letter counts). Writes meaning/line-self.tsv.
2. How far apart do repeats of a word sit? (Heikki Qvist, 4 September 2005.) For words used five times or more in the first 12,000 words: the share
   of repeats that come within 30 words of the last use, against the same with each page's words in random order. Writes meaning/word-gaps.tsv.
3. Do the words that end a line also end a paragraph? (Gabriel Landini, 19 March 2003.) The last letter of the last word of a line that ends a
   paragraph, of other lines, and of words inside a line, on the Voynich's working pages. Writes meaning/para-ends.tsv.
"""
import collections, importlib, math, pathlib, random, statistics, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
SC = importlib.import_module("parts-sort-scribes")
T = SC.T
ROOT = pathlib.Path(__file__).resolve().parents[1]
FAKES = [ROOT / f"sources/controls/quimqu-skribe/repo/scribe/manuscript_out/scribe_seed{i}.txt" for i in range(1, 6)] + [ROOT / f"sources/controls/hidden/hid2/my fake {i}.txt" for i in range(1, 6)]


def cos(a, b):
    d = sum(a[k] * b[k] for k in a)
    n = math.sqrt(sum(v * v for v in a.values()) * sum(v * v for v in b.values()))
    return d / n if n else 0.0


def halves(line):
    w = line[1:-1]
    h = len(w) // 2
    return collections.Counter(c for x in w[:h] for c in x), collections.Counter(c for x in w[h:] for c in x)


def line_self(pages):
    own, nxt = [], []
    for page in pages:
        for a, b in zip(page, page[1:]):
            if len(a) >= 6 and len(b) >= 6:
                a1, a2 = halves(a)
                _, b2 = halves(b)
                own.append(cos(a1, a2))
                nxt.append(cos(a1, b2))
    d = [x - y for x, y in zip(own, nxt)]
    return len(d), statistics.mean(own), statistics.mean(nxt), statistics.mean(d), statistics.stdev(d) / math.sqrt(len(d))


def gaps(pages, r):
    def share(P):
        words = [w for page in P for l in page for w in l][:12000]
        n = collections.Counter(words)
        last, near, all_ = {}, 0, 0
        for i, w in enumerate(words):
            if n[w] >= 5:
                if w in last:
                    all_ += 1
                    near += i - last[w] <= 30
                last[w] = i
        return near / max(1, all_), all_
    real, n = share(pages)
    mixed = []
    for _ in range(20):
        Q = []
        for page in pages:
            ws = [w for l in page for w in l]
            r.shuffle(ws)
            it = iter(ws)
            Q.append([[next(it) for _ in l] for l in page])
        mixed.append(share(Q)[0])
    return n, real, statistics.mean(mixed)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    folder, r = sys.argv[1], random.Random(3)
    books = []
    for c, name in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy")):
        g = SC.voynich(c)
        for way, label in (("A", "first way"), ("B", "second way")):
            books.append((name, label, [g[p] for p in g if p in T.DEV and T.CUR[p] == way]))
    for f in FAKES:
        g = SC.named(f)
        for way, label in (("A", "first way"), ("B", "second way")):
            books.append((("quimqu's fake " if "scribe_seed" in f.name else "my fake ") + f.stem[-1], label, [g[p] for p in g if p in T.DEV and T.CUR[p] == way]))
    rem = T.rem(folder)
    for k, v in rem.items():
        if sum(len(l) >= 6 for page in v for l in page) >= 150:
            books.append(("German, " + ("verse" if k.startswith("V") else "not verse") + ": " + k[2:], "", v))
    T.cut.__defaults__ = (12000,)
    for k, v in T.bible(folder).items():
        if k in ("Bible, German", "Bible, Latin", "Bible, Italian"):
            books.append((k.replace("Bible, ", "") + " Bible, cut into lines of eight words", "", v))
    rows1 = [("book", "pages", "pairs of lines", "first half and its own second half", "first half and the next line's second half", "difference", "standard error")]
    rows2 = [("book", "pages", "repeats counted", "share within 30 words (%)", "the same with each page's words in random order (%)", "times as many")]
    for name, way, P in books:
        try:
            n, own, nxt, d, se = line_self(P)
            if n >= 100:
                rows1.append((name, way, n, f"{own:.3f}", f"{nxt:.3f}", f"{d:.4f}", f"{se:.4f}"))
        except statistics.StatisticsError:
            pass
        n, real, mixed = gaps(P, r)
        if n >= 500:
            rows2.append((name, way, n, f"{100 * real:.1f}", f"{100 * mixed:.1f}", f"{real / mixed:.2f}"))
        print(name, way, flush=True)
    kinds = collections.defaultdict(collections.Counter)
    for l in T.copy("ZL"):
        if l["page"] in T.DEV and len(l["w"]) >= 3 and T.CUR[l["page"]] in "AB" and T.CUR[l["page"]]:
            way = {"A": "first way", "B": "second way"}[T.CUR[l["page"]]]
            kinds[way, "last word of a line that ends a paragraph"][l["w"][-1][-1]] += l["end"]
            kinds[way, "last word of any other line"][l["w"][-1][-1]] += not l["end"]
            for w in l["w"][1:-1]:
                kinds[way, "a word inside a line"][w[-1]] += 1
    rows3 = [("pages", "where the word is", "words", *(f"ends in {c} (%)" for c in "ymgnlrsod"))]
    for (way, k), c in sorted(kinds.items()):
        n = sum(c.values())
        rows3.append((way, k, n, *(f"{100 * c[x] / n:.1f}" for x in "ymgnlrsod")))
    for name, rows in (("line-self", rows1), ("word-gaps", rows2), ("para-ends", rows3)):
        (ROOT / f"meaning/{name}.tsv").write_text("# written by tools/line-self.py\n" + "\n".join("\t".join(map(str, q)) for q in rows) + "\n", encoding="utf-8", newline="\n")
        print(name, len(rows) - 1, "rows")


if __name__ == "__main__":
    main()
