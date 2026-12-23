"""Why do long Voynich words sit near long words? Many small tests on the development pages, on running text in paragraphs.

Each score is a correlation between neighbors that are not the same word or one letter off, less the same with words shuffled
inside each page (mean of 40); in brackets, how many of those 40 did as well. Development pages only.

    python -I voynich/tools/long-words-why.py
"""
import collections, importlib, pathlib, random, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
LW = importlib.import_module("long-words")
N = 40

R = [l for l in grid.read_voynich() if l["unit"] == "P" and not l.get("sequence")]
for l in R:
    l["w"] = grid.words_of(l["body"], False)
R = [l for l in R if l["w"]]
HAND = {r["page"]: r for r in grid.read_tsv(grid.HOLDOUT)}


def join(w):
    """Common groups counted as one letter."""
    for a in ("cth", "ckh", "cph", "cfh", "iiin", "iin", "in", "iir", "ir", "ch", "sh", "ee"):
        w = w.replace(a, "#")
    return w


def cor(P):
    if len(P) < 30:
        return 0.0
    a, b = zip(*P)
    ma, mb = st.mean(a), st.mean(b)
    d = (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** .5
    return sum((x - ma) * (y - mb) for x, y in P) / d if d else 0.0


def shuffled(lines, r):
    g = collections.defaultdict(list)
    for l in lines:
        g[l["page"]] += l["w"]
    for v in g.values():
        r.shuffle(v)
    return [{**l, "w": [g[l["page"]].pop() for _ in l["w"]]} for l in lines]


def side(lines):
    return [(a, b) for l in lines for a, b in zip(l["w"], l["w"][1:])]


def test(name, lines, pairs=side, f=len, g=len, most=1):
    s = lambda L: cor([(f(a), g(b)) for a, b in pairs(L) if LW.off(a, b) > most])
    r = random.Random(20261222)
    real, null = s(lines), [s(shuffled(lines, r)) for _ in range(N)]
    print(f"{name:52}{len(pairs(lines)):6} pairs {real - st.mean(null):+.3f}  ({sum(x >= real for x in null)}/{N})", flush=True)


if __name__ == "__main__":
    test("all", R); test("two letters apart left out too", R, most=2); test("groups like ch and iin counted as one letter", R, f=lambda w: len(join(w)), g=lambda w: len(join(w)))
    for k in ("currier", "section"):
        for v, n in collections.Counter(l[k] for l in R).most_common():
            if n > 60: test(f"{k} {v}", [l for l in R if l[k] == v])
    hk = next((k for k in next(iter(HAND.values())) if "davis" in k or "hand" in k), None)
    if hk:
        for v, n in collections.Counter(HAND[l["page"]][hk] for l in R).most_common():
            if n > 60: test(f"{hk} {v}", [l for l in R if HAND[l["page"]][hk] == v])
    for i in range(6): test(f"words {i + 1} and {i + 2} of the line", R, pairs=lambda L, i=i: [(l["w"][i], l["w"][i + 1]) for l in L if len(l["w"]) > i + 2])
    test("last two words of the line", R, pairs=lambda L: [tuple(l["w"][-2:]) for l in L if len(l["w"]) > 2])
    nx = lambda L: [(a, b) for a, b in zip(L, L[1:]) if a["page"] == b["page"]]
    test("last word, then first of the next line", R, pairs=lambda L: [(a["w"][-1], b["w"][0]) for a, b in nx(L)])
    for k in range(3): test(f"word above, shifted by {k}", R, pairs=lambda L, k=k: [(x, y) for a, b in nx(L) for x, y in zip(a["w"][k:], b["w"])])
    ln = [l for l in R]; test("half with long page averages removed: length minus next", ln, f=lambda w: min(len(w), 5), g=lambda w: min(len(w), 5)); test("only whether a word is long (7 or more)", R, f=lambda w: len(w) > 6, g=lambda w: len(w) > 6); test("only whether a word is short (3 or less)", R, f=lambda w: len(w) < 4, g=lambda w: len(w) < 4)
    for a in ("e", "i", "o", "d", "a", "l", "r", "s", "y", "q", "[ktpf]", "ch|sh"):
        c = lambda w, a=a: len(re.findall(a, w)); test(f"how many {a} : how many {a}", R, f=c, g=c)
        test(f"how many {a} : length of the next word", R, f=c)
