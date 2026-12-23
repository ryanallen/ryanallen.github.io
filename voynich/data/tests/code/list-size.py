
"""If every Voynich word was looked up in a list, how long was the list?

    python voynich/tools/list-size.py FOLDER          FOLDER as in texts_all.py

The list held at least every different word on the pages. How many more it held, words never needed, is guessed two ways: Chao's lower bound (the
different words, plus once-used squared over twice twice-used), and by halves: the share of the words on the second half of the pages (every other
page) that the first half never used, counted by running words, which says how often the writer still went to a new entry. Words with a sign nobody
could read are left out. The same length of text from Bibles, old German books and the fakes for comparison. Writes meaning/list-size.tsv.
"""
import collections, importlib, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    T, H = importlib.import_module("texts_all"), importlib.import_module("hidden-letters")
    clean = lambda P: [[w for l in page for w in l if "?" not in w] for page in P]
    texts = [("Voynich", "Voynich", clean(T.pages(T.copy("ZL")))), ("Voynich", "Voynich, second typed copy", clean(T.pages(T.copy("IT"))))]
    for f in sorted((grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt")):
        texts.append(("fake", f"fake {f.stem[-1]}", clean(H.book(f, set(T.DEV))[0])))
    for kind, D in (("Bible", T.bible(sys.argv[1])), ("old German book", T.rem(sys.argv[1]))):
        texts += [(kind, k, clean(v)) for k, v in D.items()]
    most, rows = sum(map(len, texts[0][2])), []
    for kind, name, P in texts:
        P, n = [p for p in P if p], 0
        Q = []
        for p in P:
            if n < most:
                Q.append(p[:most - n])
                n += len(Q[-1])
        if n < .7 * most:
            continue
        c = collections.Counter(w for p in Q for w in p)
        once, twice = sum(v == 1 for v in c.values()), sum(v == 2 for v in c.values())
        first = {w for p in Q[::2] for w in p}
        second = [w for p in Q[1::2] for w in p]
        rows.append((kind, name, str(n), str(len(c)), str(once), f"{100 * once / len(c):.0f}", f"{len(c) + once * once / 2 / max(twice, 1):.0f}", f"{100 * sum(w not in first for w in second) / len(second):.1f}"))
    (grid.ROOT / "meaning/list-size.tsv").write_text("# written by tools/list-size.py\n" + "\n".join("\t".join(q) for q in [("kind", "text", "words", "different", "once", "once_share", "at_least", "new_in_second_half"), *rows]) + "\n", encoding="utf-8", newline="\n")
    for q in rows:
        if q[0] in ("Voynich", "fake"):
            print(*q, sep="\t")
    for kind in ("Bible", "old German book"):
        R = sorted((q for q in rows if q[0] == kind), key=lambda q: int(q[3]))
        for q in (R[0], R[len(R) // 2], R[-1]):
            print(len(R), *q, sep="\t")


if __name__ == "__main__":
    main()

