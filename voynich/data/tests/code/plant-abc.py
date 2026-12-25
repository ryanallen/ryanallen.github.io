"""Were the plant pages in ABC order? The front and back of a leaf stay together however a book is rebound, so in an ABC plant book they
nearly always start with the same letter. Do they in the Voynich?

    python -X utf8 voynich/tools/plant-abc.py          writes meaning/plant-abc.tsv

Leaves with a plant page on both sides, working pages only, by one writer. For each of the first six words of a page: is the first letter the
same on both sides, with and without the tall letter (k t p f) at the front, and are the first two letters the same? Beside that, the same
count with the backs dealt out again at random among the same writer's leaves, 5,000 times. The same for a plant book in ABC order,
the French Circa instans (Dorveaux 1913), as if it had two plants to a leaf.

The star pages the same way: each paragraph's first word beside the next paragraph's on its page, against the paragraphs of that writer mixed up
across the star pages, and against each page's own paragraphs mixed up. The second and third words of the paragraphs the same way, to see
if the first word is special. For Circa instans, each entry beside the next.
"""
import csv, pathlib, random, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT = pathlib.Path(__file__).resolve().parents[1]
N = 5000


def eva(w):
    """The word's letters, with ch, sh and the benched tall letters one letter each."""
    return re.findall(r"c[ktpf]h|ch|sh|.", w)


def bare(s):
    return s[1:] if len(s) > 1 and s[0] in ("k", "t", "p", "f") else s


FORMS = {"first letter": lambda s: tuple(s[:1]), "first letter, tall letter taken off": lambda s: tuple(bare(s)[:1]),
         "first two letters, tall letter taken off": lambda s: tuple(bare(s)[:2])}


def score(pairs, groups, r):
    """How many pairs match, the mean when the second halves are dealt out again within each group, and how often luck does as well."""
    real = sum(a == b for a, b in pairs)
    luck = []
    for _ in range(N):
        n = 0
        for g in groups:
            B = [pairs[i][1] for i in g]
            r.shuffle(B)
            n += sum(pairs[i][0] == b for i, b in zip(g, B))
        luck.append(n)
    return real, sum(luck) / N, (sum(x >= real for x in luck) + 1) / (N + 1)


def voynich(name="ZL"):
    hand, words = {}, {}
    with open(ROOT / "pages/holdout.tsv", encoding="utf-8") as f:
        for q in csv.DictReader((l for l in f if l[0] != "#"), delimiter="\t"):
            if q["section"] == "H" and q["set"] == "development":
                hand[q["page"]] = q["hand"]
    for l in T.copy(name):
        if l["page"] in hand:
            words.setdefault(l["page"], []).extend(l["w"])
    leaves = [(p, p[:-1] + "v") for p in words if p.endswith("r") and p[:-1] + "v" in words and hand[p] == hand[p[:-1] + "v"]]
    return leaves, words, hand


def chain(items, groups, r):
    """How many neighbors in ITEMS (lists, one a page) match; luck mixes the items up inside each of GROUPS (lists of page numbers)."""
    count = lambda P: sum(a == b for q in P for a, b in zip(q, q[1:]))
    real, luck = count(items), []
    for _ in range(N):
        n = 0
        for g in groups:
            flat = [x for i in g for x in items[i]]
            r.shuffle(flat)
            for i in g:
                k = len(items[i])
                n += sum(a == b for a, b in zip(flat[:k], flat[1:k]))
                flat = flat[k:]
        luck.append(n)
    return sum(len(q) - 1 for q in items if q), real, sum(luck) / N, (sum(x >= real for x in luck) + 1) / (N + 1)


def stars(name, k=0):
    hand, out = {}, {}
    with open(ROOT / "pages/holdout.tsv", encoding="utf-8") as f:
        for q in csv.DictReader((l for l in f if l[0] != "#"), delimiter="\t"):
            if q["section"] == "S" and q["set"] == "development":
                hand[q["page"]] = q["hand"]
    for l in T.copy(name):
        if l["page"] in hand and l["start"] and len(l["w"]) > k:
            out.setdefault(l["page"], []).append(l["w"][k])
    return out, hand


def french():
    out = []
    on = False
    for l in (ROOT / "sources/latin-notes/herbals/BIUSante_131702B.txt").read_text(encoding="utf-8").splitlines():
        l = " ".join(l.split())
        if re.search(r"^[A-ZÀ-ÝŒ’' .-]{4,40}$", l) and sum(c.isalpha() for c in l) >= 4:
            on = l.startswith("AMIDUM") or on
            if on and l.startswith("GLOSSAIRE"):
                break
            if on:
                out.append(re.sub(r"[^A-Z]", "", l.upper()))
    return [w for w in out if w]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    r, rows = random.Random(4), []
    for copy in ("ZL", "IT", "RF"):
        leaves, words, hand = voynich(copy)
        for k in range(6):
            L = [(a, b) for a, b in leaves if len(words[a]) > k and len(words[b]) > k]
            H = {}
            for i, (a, b) in enumerate(L):
                H.setdefault(hand[a], []).append(i)
            for form, f in FORMS.items():
                real, luck, p = score([(f(eva(words[a][k])), f(eva(words[b][k]))) for a, b in L], list(H.values()), r)
                rows.append((f"Voynich ({copy})", f"word {k + 1}", form, len(L), real, f"{luck:.1f}", f"{p:.3f}"))
    for book, E in (("Circa instans, French", french()),):
        print(E[:12], len(E))
        pairs = [(E[i], E[i + 1]) for i in range(0, len(E) - 1, 2)]
        for form, n in (("first letter", 1), ("first two letters", 2)):
            real, luck, p = score([(a[:n], b[:n]) for a, b in pairs], [list(range(len(pairs)))], r)
            rows.append((book, "plant name", form, len(pairs), real, f"{luck:.1f}", f"{p:.4f}"))
    for copy in ("ZL", "IT"):
        for k in range(3):
            W, hand = stars(copy, k)
            pp = list(W)
            by = {}
            for i, p in enumerate(pp):
                by.setdefault(hand[p], []).append(i)
            for form, f in FORMS.items():
                items = [[f(eva(w)) for w in W[p]] for p in pp]
                for how, g in (("mixed across pages", list(by.values())), ("mixed inside each page", [[i] for i in range(len(pp))])):
                    n, real, luck, p = chain(items, g, r)
                    rows.append((f"Voynich star pages ({copy})", f"word {k + 1} of a paragraph, {how}", form, n, real, f"{luck:.1f}", f"{p:.4f}"))
    n, real, luck, p = chain([[w[:1] for w in french()]], [[0]], r)
    rows.append(("Circa instans, French", "plant name, each beside the next", "first letter", n, real, f"{luck:.1f}", f"{p:.4f}"))
    (ROOT / "meaning/plant-abc.tsv").write_text("# written by tools/plant-abc.py\nbook\tword\twhat\tleaves\tsame\tluck\tp\n" + "\n".join("\t".join(map(str, q)) for q in rows) + "\n", encoding="utf-8", newline="\n")
    for q in rows:
        print(*q, sep=" | ")


if __name__ == "__main__":
    main()
