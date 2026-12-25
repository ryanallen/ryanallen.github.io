"""Does a plant page have words of its own, the way a chapter keeps using the name of its plant?

    python -X utf8 voynich/tools/own-words.py          writes meaning/own-words.tsv

Bruce Grant, mailing list, 24 November 1998: "In Ashkam's herbal, are the plant names ever used again in the page after the initial
introduction?" An own word here is a word used twice or more on one page and on no other page of the set. Each set is measured beside
itself with its words dealt out to its pages in random order (200 times, page lengths kept). The Voynich's plant pages go by the two
ways of writing, on both typed copies, on the working pages. Beside them, chapters of Konrad of Megenberg's Book of Nature (about 1350,
animals, trees, herbs and stones; Pfeiffer's edition of 1861, archive.org's machine-read text, so misread words lower its count), each
cut to the length of a Voynich plant page. The last columns: how often an own word is among the first ten words of its page, beside the
share expected if the page's words were in random order. Ten fakes that say nothing are cut the same way, page for page.
"""
import collections, importlib, pathlib, random, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
T = importlib.import_module("texts_all")
LS = importlib.import_module("line-self")
ROOT = pathlib.Path(__file__).resolve().parents[1]
BOOK = ROOT / "sources/latin-notes/hands/megenberg/dasbuchdernatur00pfeigoog.txt"


def plant_pages():
    q = [l.split("\t") for l in (ROOT / "pages/text-pages.tsv").read_text(encoding="utf-8").splitlines()]
    i = q[0].index("illustration")
    return {l[0] for l in q[1:] if l[i] == "H"}


def megenberg(lengths, r, start):
    t = BOOK.read_text(encoding="utf-8", errors="replace")
    H = [m.start() for m in re.finditer(r"(?m)^\s*\d{1,3}\s*[.,]?\s*V[O0]N [A-ZÄÖÜ .,\-]{3,40}", t)]
    C = []
    for a, b in zip(H, H[1:]):
        w = [T.norm(x) for x in t[a:b].split()]
        C.append([x for x in w if len(x) > 1][:max(lengths) + 5])
    C = [c for c in C[start:] if len(c) >= 40]
    return [c[:n] for c, n in zip(C, lengths)]


def alchemical():
    """The alchemical herbal, one plant to a page, Marco Ponzi's reading of a Latin book of 1400-1450 from northern Italy"""
    C, on = [], False
    for l in (ROOT / "sources/controls/alchemical-herbal-ponzi.src").read_text(encoding="utf-8").splitlines():
        if l.startswith("@section 2"):
            C.append([])
        elif C and l.startswith("  "):
            C[-1] += [x for x in (T.norm(w) for w in re.sub(r"\{.*?\}", " ", l).split()) if len(x) > 1]
    return C


def german_herbal():
    """A printed German herbal, from the texts Gaskell and Bowern gathered: a chapter starts at a line like "Knoblach iiii Capi." """
    t = (ROOT / "sources/gaskell-bowern/data/texts/meaningful/texts/Historical - German - Technical - German Herbarium.txt").read_text(encoding="utf-8")
    H = [m.start() for m in re.finditer(r"(?m)^\S+ .{0,18}[Cc]api\w*\.? *$", t) if not re.match(r"(in |dem |capit|b.ch|sp)", t[m.start():])]
    return [[x for x in (T.norm(w) for w in t[a:b].split()) if len(x) > 1] for a, b in zip(H, H[1:] + [len(t)])]


def herbals(n):
    """Both plant books, each chapter cut to the length of a Voynich plant page"""
    out = []
    for name, C in (("An Italian plant book in Latin, 1400s", alchemical()), ("A German plant book, 1400s", german_herbal())):
        C = [c for c in C if len(c) >= 30]
        C = C[:len(n)]
        out.append((f"{name}, {len(C)} plants, cut to the same lengths", [c[:k] for c, k in zip(C, n)]))
    return out


def own(P):
    where = collections.defaultdict(set)
    for i, p in enumerate(P):
        for w in p:
            where[w].add(i)
    return [[w for w, n in collections.Counter(p).items() if n > 1 and len(where[w]) == 1] for p in P]


def measure(P, r, rounds=200):
    O = own(P)
    share = 100 * sum(map(bool, O)) / len(P)
    bag, S = [w for p in P for w in p], []
    for _ in range(rounds):
        r.shuffle(bag)
        k, Q = 0, []
        for p in P:
            Q.append(bag[k:k + len(p)])
            k += len(p)
        S.append(100 * sum(map(bool, own(Q))) / len(P))
    S.sort()
    early, chance = [], []
    for p, o in zip(P, O):
        for w in o:
            early.append(w in p[:10])
            hit = 0
            for _ in range(50):
                hit += any(x < 10 for x in r.sample(range(len(p)), p.count(w)))
            chance.append(hit / 50)
    return share, st.mean(S), S[int(.975 * len(S))], sum(map(len, O)), 100 * st.mean(early) if early else 0, 100 * st.mean(chance) if chance else 0


def self_test():
    r = random.Random(1)
    bag = [f"w{int(r.paretovariate(1))}" for _ in range(8000)]
    P = [bag[i:i + 80] for i in range(0, 8000, 80)]
    a = measure(P, r, 40)
    Q = [[f"name{i}"] + p[:40] + [f"name{i}"] + p[40:] for i, p in enumerate(P)]
    b = measure(Q, r, 40)
    assert b[0] == 100 and b[4] > 80 and a[0] < a[2] + 12, (a, b)


def main():
    self_test()
    A = [c for c in alchemical() if len(c) > 2]
    print("Italian plant book: the plant's name, as spelled in the title, comes again on", sum(c[2:].count(c[1]) > 0 for c in A), "of", len(A), "pages")
    r, rows, H = random.Random(8), [], plant_pages()
    for name, c in (("The Voynich", "ZL"), ("The Voynich, second typed copy", "IT")):
        for cur, way in (("A", "first way"), ("B", "second way")):
            g = collections.OrderedDict()
            for l in T.copy(c):
                if l["page"] in H and T.CUR[l["page"]] == cur:
                    g.setdefault(l["page"], []).extend(l["w"])
            P = [p for p in g.values() if len(p) >= 30]
            rows.append((f"{name}, plant pages, {way}", P))
            off = []
            for page in g:
                L = [l for l in T.copy(c) if l["page"] == page]
                off.append([re.sub(r"^[ptkf](?=.{3})", "", l["w"][0]) if l["start"] and i == 0 else w for l in L for i, w in enumerate(l["w"])])
            rows.append((f"{name}, plant pages, {way}, paragraphs' tall first letter off", [p for p in off if len(p) >= 30]))
            if c == "ZL":
                n = [len(p) for p in P]
                rows += [(f"Book of Nature, {len(P)} chapters cut to the same lengths, set {k + 1}", megenberg(n, r, s)) for k, s in enumerate((60, 170, 280))]
                rows += herbals(n)
    for f in LS.FAKES:
        g = LS.SC.named(f)
        for cur, way in (("A", "first way"), ("B", "second way")):
            P = [[w for l in g[p] for w in l] for p in g if p in H and p in T.DEV and T.CUR[p] == cur]
            rows.append((("quimqu's fake " if "scribe_seed" in f.name else "my fake ") + f.stem[-1] + f", the same pages, {way}", [p for p in P if len(p) >= 30]))
    with open(ROOT / "meaning/own-words.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/own-words.py\ntext\tpages\twords to a page\tpages with a word of their own (%)\tsame, words in random order (%)\ttop of the random range (%)\town words\tamong the first ten words (%)\texpected (%)\n")
        for name, P in rows:
            m = measure(P, r)
            q = (name, len(P), round(st.mean(map(len, P))), *(round(x) for x in m))
            f.write("\t".join(map(str, q)) + "\n")
            print(*q, sep=" | ", flush=True)


if __name__ == "__main__":
    main()
