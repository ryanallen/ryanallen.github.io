"""Teach a fake to look two letters back when it puts q on a word, as the real book does.

    python voynich/tools/fake-two-back.py IN OUT [--one|--sh]     IN: a folder of fakes in the skribe's layout; OUT: where the changed copies go
    python voynich/tools/fake-two-back.py --score NAME=DIR ...   what the order of words adds in each folder's fakes (parts-sort-scribes.py)

In the real book a word that can come with or without q in front (okedy and qokedy) takes it more after a word in edy than after other words
in y. The skribe and our fake pick the q from the last letter alone. Here the q is picked again on every word that can take it and does not
start its line, with the odds the real book has after the last two letters of the word before (learned on the odd leaves only, pulled toward
the odds after the last letter where the two letters are rare). Nothing else in the fake changes. Prints how many words changed. With --one the q is picked again from the last letter alone,
which changes as many words and teaches nothing new: the copies to compare with. With --sh it is picked from the last letter and from
whether the word before starts with sh, which is where the real book's tie between the starts of neighbors sits (habit-or-message.py). --score writes meaning/fake-two-back.tsv.
"""
import collections, pathlib, random, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
REAL = grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out/real.txt"
LINE = re.compile(r"(<[^.>]+)\.([^>]*>\s*)(.*)")


def lines(path):
    """(head, page, [tokens]): tokens are words, dots and tags, so a line can be put back as it was."""
    for t in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        q = LINE.match(t)
        yield (q[1] + "." + q[2], q[1][1:], [x for x in re.split(r"(\.|<[^>]*>)", q[3]) if x]) if q else (t, None, None)


base = lambda w: w[1:] if w.startswith("qo") else w if w.startswith("o") else None
words = lambda toks: [i for i, x in enumerate(toks) if x != "." and x[0] != "<"]


def learn():
    """The words that come both ways, and the share with q after each last two letters."""
    L = [[toks[i] for i in words(toks)] for _, page, toks in lines(REAL) if page and int((re.match(r"f(\d+)", page) or [0, 86])[1]) % 2 == 1]
    n = collections.Counter(w for l in L for w in l)
    both = {b for b in n if b.startswith("o") and n[b] >= 2 and n["q" + b] >= 2}
    one, two, sh = collections.defaultdict(lambda: [0, 0]), collections.defaultdict(lambda: [0, 0]), collections.defaultdict(lambda: [0, 0])
    for l in L:
        for a, w in zip(l, l[1:]):
            if base(w) in both:
                one[a[-1:]][w[0] == "q"] += 1
                two[a[-2:]][w[0] == "q"] += 1
                sh[a[:2] == "sh", a[-1:]][w[0] == "q"] += 1
    every = sum(v[1] for v in one.values()) / sum(sum(v) for v in one.values())
    r1 = {k: (v[1] + 4 * every) / (sum(v) + 4) for k, v in one.items()}
    if "--sh" in sys.argv:  # the odds after a word that starts with sh, and after one that does not, for each last letter
        return both, lambda a: (sh[a[:2] == "sh", a[-1:]][1] + 6 * r1.get(a[-1:], every)) / (sum(sh[a[:2] == "sh", a[-1:]]) + 6)
    if "--one" in sys.argv:
        return both, lambda a: r1.get(a[-1:], every)
    return both, lambda a: (two[a[-2:]][1] + 6 * r1.get(a[-1:], every)) / (sum(two[a[-2:]]) + 6) if a[-2:] in two else r1.get(a[-1:], every)


def score():
    import concurrent.futures as cf, csv, importlib
    SC = importlib.import_module("parts-sort-scribes")
    T = SC.T
    hand = {q["page"]: q["hand"] for q in csv.DictReader(open(grid.ROOT / "pages/text-pages.tsv", encoding="utf-8"), delimiter="\t")}
    sets = {"second way, all": lambda p: T.CUR[p] == "B", "second way, scribe 3": lambda p: T.CUR[p] == "B" and hand[p] == "3"}
    books = {"Voynich": SC.voynich("ZL"), "Voynich, second typed copy": SC.voynich("IT")}
    for a in sys.argv[2:]:
        name, d = a.split("=")
        for f in sorted(pathlib.Path(d).glob("* ?.txt")):
            books[f"{f.stem}, {name}"] = SC.named(f)
    jobs = [(s, n, [g[p] for p in g if p in T.DEV and keep(p)], 8) for s, keep in sets.items() for n, g in books.items()]
    rows = [("pages", "text", "words", "across", "spread", "across_traded", "spread_traded", "order")]
    with cf.ProcessPoolExecutor(12) as ex:
        for q in ex.map(SC.order, jobs):
            rows.append((q[0], q[1], str(q[2]), *(f"{x:.4f}" for x in q[3:])))
            print(*rows[-1], sep="\t", flush=True)
    (grid.ROOT / "meaning/fake-two-back.tsv").write_text("# written by tools/fake-two-back.py --score\n" + "\n".join("\t".join(q) for q in rows) + "\n", encoding="utf-8", newline="\n")


def main():
    if sys.argv[1] == "--score":
        return score()
    src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    both, odds = learn()
    for f in sorted(src.glob("my fake ?.txt")):
        r, text, changed, could = random.Random(3), [], 0, 0
        for head, page, toks in lines(f):
            if page:
                at = words(toks)
                for i, j in zip(at, at[1:]):
                    b = base(toks[j])
                    if b in both:
                        new = ("q" + b) if r.random() < odds(toks[i]) else b
                        could, changed = could + 1, changed + (new != toks[j])
                        toks[j] = new
                head += "".join(toks)
            text.append(head)
        (out / f.name).write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
        print(f.name, could, "words could take q,", changed, "changed", flush=True)


if __name__ == "__main__":
    main()
