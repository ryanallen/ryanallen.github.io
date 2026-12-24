"""Is there one of a few common words on nearly every line, as words like "the" and "that" would be? Claus Anders's idea (mailing list, 28 March 2002).

    python voynich/tools/particles.py

His ten: shedar or shedal, shedy, olshedy, okedy, olkedy, oltedy, otedy, olkaiin, okaiin, otaiin. For each book, on the working pages written
each way, over lines of three words or more: the share of lines with at least one of them, and the same after the words of each page are dealt
out again among its lines (200 times; the middle, and the range that holds 95 in 100). If they sit one to a line like small words of a language,
the real share is above that range; if they bunch, it is below. The same for the ten commonest words of each book, whatever they are, so a fake
or another language can be compared. For the Voynich in two typed copies, quimqu's five fakes, our five, and the German, Latin and Italian
Bibles cut into lines of eight words. Writes meaning/particles.tsv.
"""
import collections, importlib, pathlib, random, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
SC = importlib.import_module("parts-sort-scribes")
T = SC.T
CUR = importlib.import_module("parts-sort").F.CUR
HIS = ["shedar", "shedal", "shedy", "olshedy", "okedy", "olkedy", "oltedy", "otedy", "olkaiin", "okaiin", "otaiin"]


def share(P, words):
    L = [l for page in P for l in page if len(l) >= 3]
    return sum(any(tuple(w) in words for w in l) for l in L) / len(L), len(L)


def dealt(P, r):
    out = []
    for page in P:
        ws = [w for l in page for w in l]
        r.shuffle(ws)
        it = iter(ws)
        out.append([[next(it) for _ in l] for l in page])
    return out


def row(name, pages, P, words, which):
    real, n = share(P, words)
    r = random.Random(1)
    s = sorted(share(dealt(P, r), words)[0] for _ in range(200))
    per = sum(tuple(w) in words for page in P for l in page for w in l) / sum(len(l) for page in P for l in page)
    return (name, pages, which, str(n), f"{100 * per:.1f}", f"{100 * real:.1f}", f"{100 * s[100]:.1f}", f"{100 * s[5]:.1f}", f"{100 * s[194]:.1f}", "above" if real > s[194] else "below" if real < s[5] else "inside")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    his = {tuple(CUR.get(u, "*") for u in grid.currier_signs(w)) for w in HIS}
    books = {"Voynich": SC.voynich("ZL"), "Voynich, second typed copy": SC.voynich("IT")}
    for f in sorted((grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt")):
        books["quimqu's fake " + f.stem[-1]] = SC.named(f)
    for f in sorted((grid.ROOT / "sources/controls/hidden/hid2").glob("my fake ?.txt")):
        books[f.stem] = SC.named(f)
    rows = [("book", "pages", "which words", "lines of three words or more", "share of all words (%)", "lines with one of them (%)", "after dealing out: middle (%)", "low (%)", "high (%)", "the real share is")]
    for name, g in books.items():
        for way, said in (("B", "second way"), ("A", "first way")):
            P = [g[p] for p in g if p in T.DEV and T.CUR[p] == way]
            top = {w for w, _ in collections.Counter(tuple(w) for page in P for l in page for w in l).most_common(10)}
            for words, which in ((his, "Claus Anders's ten"), (top, "its own ten commonest")):
                rows.append(row(name, said, P, words, which))
                print(*rows[-1], sep="\t", flush=True)
    T.cut.__defaults__ = (20000,)
    B = T.bible("sources/corpora" if len(sys.argv) < 2 else sys.argv[1])
    for lang in ("German", "Latin", "Italian"):
        P = [[[tuple(w) for w in l] for l in page] for page in B["Bible, " + lang]]
        top = {w for w, _ in collections.Counter(w for page in P for l in page for w in l).most_common(10)}
        rows.append(row(lang + " Bible", "", P, top, "its own ten commonest"))
        print(*rows[-1], sep="\t", flush=True)
    (grid.ROOT / "meaning/particles.tsv").write_text("# written by tools/particles.py\n" + "\n".join("\t".join(q) for q in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
