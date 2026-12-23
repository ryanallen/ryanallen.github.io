
"""Can a code that builds each word from two or three parts, each hiding a letter, match the Voynich on everything at once?

    python voynich/tools/part-codes.py FOLDER          FOLDER as in texts_all.py

Every Voynich word (Currier's letters) is cut into a start and an end, at the place where both pieces are commonest (20 rounds of counting and cutting
again). A Bible (Latin, Italian, German) is taken two letters at a time. Each letter has N starts and N ends of its own, drawn by how common they are and never shared
with another letter, so a reader with the book can undo it, and
a word is a start for the first letter and an end for the second. The writer sometimes picks the start that best fits the end of the word before, and
sometimes the end that best fits the start just written, and otherwise either any of the N alike or the ones common in the Voynich more often (favorites); how often is set so that two numbers match the Voynich: the link between touching letters across a space,
and how much a letter gives away the next one inside a word. Nothing is set for the other three: the link between far letters, how many different words there are
in 12,000, and how many are used once. The Naibbe code (Greshko 2025, real Latin, two or one letters a word) is measured the same way, as published.
Three parts are the same with a middle: a start, a middle and an end for each three letters, the middle and the end each fitted to the part before (words
of two signs can't be cut in three, so this code never writes them). Links as in far-letters.py, sharing as in line-scramble.py. The mean of three Bibles and two code books. Writes meaning/part-codes.tsv.
"""
import collections, concurrent.futures as cf, importlib, math, pathlib, random, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
F, C, S = importlib.import_module("firth-parts"), importlib.import_module("code-choices"), importlib.import_module("line-scramble")
CHOICES, WORDS = (2, 3, 5, 10, 20, 40), 12000


def cut(words):
    """words: {word: count}. The start and end of each word."""
    a, b = collections.Counter(), collections.Counter()
    for w, n in words.items():
        for i in range(1, len(w)):
            a[w[:i]] += n / (len(w) - 1)
            b[w[i:]] += n / (len(w) - 1)
    for _ in range(20):
        at = {w: max(range(1, len(w)), key=lambda i: a[w[:i]] * b[w[i:]]) for w in words if len(w) > 1}
        a, b = collections.Counter(), collections.Counter()
        for w, i in at.items():
            a[w[:i]] += words[w]
            b[w[i:]] += words[w]
    return a, b


def cut3(words):
    """words: {word: count}, three signs or more. The start, middle and end of each word."""
    split = lambda w: [(i, j) for i in range(1, len(w) - 1) for j in range(i + 1, len(w))]
    c = [collections.Counter() for _ in range(3)]
    for w, n in words.items():
        for i, j in split(w):
            for k, x in enumerate((w[:i], w[i:j], w[j:])):
                c[k][x] += n / len(split(w))
    for _ in range(20):
        at = {w: max(split(w), key=lambda q: c[0][w[:q[0]]] * c[1][w[q[0]:q[1]]] * c[2][w[q[1]:]]) for w in words}
        c = [collections.Counter() for _ in range(3)]
        for w, (i, j) in at.items():
            for k, x in enumerate((w[:i], w[i:j], w[j:])):
                c[k][x] += words[w]
    return c


def likes(pairs):
    """How much more often y follows x than it comes anywhere."""
    both, x, y = collections.Counter(pairs), collections.Counter(a for a, _ in pairs), collections.Counter(b for _, b in pairs)
    n = len(pairs)
    return lambda p, q: math.log((both[p, q] + .5 * y[q] / n) / (x[p] + .5) / (y[q] / n)) if y[q] else -9


def numbers(P, r):
    """[pages: lines: words] -> touching, inside, far, different words, used once (%)"""
    w = [w for p in P for l in p for w in l][:WORDS]
    c = collections.Counter(w)
    return C.link(P, r), S.share(P, r)[0], C.link(P, r, 0, -1), len(c), 100 * sum(v == 1 for v in c.values()) / len(c)


def pages(out):
    L = [out[i:i + 8] for i in range(0, len(out), 8)]
    return [L[i:i + 23] for i in range(0, len(L), 23)]


def kit(P, k=2):
    """What the writer needs to copy the habits of the pages P: the numbers to match, the starts and ends with their counts, and what follows what."""
    W = collections.Counter(w for page in P for l in page for w in l if len(w) >= k)
    parts = cut(W) if k == 2 else cut3(W)
    over = likes([(v[-1], w[0]) for page in P for l in page for v, w in zip(l, l[1:])])
    within = likes([(x, y) for page in P for l in page for w in l for x, y in zip(w, w[1:])])
    return numbers(P, random.Random(1)), parts, over, within


def write(kit, text, n, seed, space, inside, lean=False):
    """text: letters two or three at a time. A word for each, in pages, with N choices for each letter in each part."""
    _, parts, over, within = kit
    g, r, names = np.random.default_rng(seed), random.Random(seed), sorted({c for q in text for c in q})
    book = []
    for c in parts:
        X, p = list(c), np.array(list(c.values()), float)
        drawn = g.choice(len(X), min(n * len(names), len(X)), replace=False, p=p / p.sum())  # one part, one letter, so the reader can undo it
        book.append({x: [X[i] for i in drawn[j::len(names)]] for j, x in enumerate(names)})
    pick = (lambda q, c: r.choices(q, [c[z] for z in q])[0]) if lean else (lambda q, c: r.choice(q))
    out = []
    for at, group in enumerate(text):
        w = ()
        for k, x in enumerate(group):
            q, fit = book[k][x], (over, out[-1][-1]) if k == 0 and at % 8 and out else (within, w[-1] if w else None)
            if fit[1] is not None and r.random() < (space if k == 0 else inside):
                v = [fit[0](fit[1], z[0]) for z in q]
                q = [z for z, y in zip(q, v) if y == max(v)]
            w += pick(q, parts[k])
        out.append(w)
    return pages(out)


def tuned(kit, text, n, seed, lean=False):
    """The same, with the writer careful just often enough to match the touching link and the letters inside words."""
    goal, space, inside = kit[0], .5, .5
    for _ in range(3):  # each knob moves the other number a little, so go round
        lo, hi = 0, 1
        for _ in range(6):
            space = (lo + hi) / 2
            lo, hi = (space, hi) if C.link(write(kit, text, n, seed, space, inside, lean), random.Random(1), n=1) < goal[0] else (lo, space)
        lo, hi = 0, 1
        for _ in range(6):
            inside = (lo + hi) / 2
            lo, hi = (inside, hi) if S.share(write(kit, text, n, seed, space, inside, lean), random.Random(1))[0] < goal[1] else (lo, inside)
    return write(kit, text, n, seed, space, inside, lean)


def one(job):
    P, text, n, seed, lean, k = job
    return numbers(tuned(kit(P, k), text, n, seed, lean), random.Random(2))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    T, rows = importlib.import_module("texts_all"), []

    def say(*q):
        rows.append(tuple(map(str, q[:3])) + tuple(f"{x:.3f}" if i in (0, 2) else f"{x:.0f}" for i, x in enumerate(q[3])))
        print(*rows[-1], sep="\t", flush=True)
    code = lambda P: [[[tuple(F.CUR.get(u, "*") for u in grid.currier_signs(w)) for w in l] for l in page] for page in P]
    T.cut.__defaults__ = (60000,)
    B, plain = T.bible(sys.argv[1]), {2: [], 3: []}
    for lang in ("Latin", "Italian", "German"):
        s = [c for page in B["Bible, " + lang] for l in page for w in l for c in re.sub(r"[\W\d_]", "", w)]
        for k in plain:
            plain[k].append([s[i:i + k] for i in range(0, k * WORDS, k)])
    for way, said in (("A", "first way"), ("B", "second way")):
        P = code(T.pages([l for l in T.copy("ZL") if l["page"] in T.DEV and T.CUR[l["page"]] == way]))
        K = kit(P)
        say(said, "the Voynich", "", K[0])
        with cf.ProcessPoolExecutor(12) as ex:
            for k, unit in ((2, "a start and an end for each two letters"), (3, "a start, a middle and an end for each three letters")):
                for lean, what in ((False, "any of them alike"), (True, "favorites more often")):
                    todo = [(P, text, n, seed, lean, k) for n in CHOICES for text in plain[k] for seed in range(2)]
                    got = list(ex.map(one, todo))
                    for i, n in enumerate(CHOICES):
                        say(said, f"{unit}, {what}", n, np.mean(got[6 * i:6 * i + 6], 0))
    for name, f in (("the Naibbe code, real Latin", "naibbe/nathist_output_ciphertext.txt"), ("the Naibbe code, some spaces moved", "naibbe/nathist_output_ciphertext_respaced.txt")):
        w = [q for q in re.split(r"[.\s]+", (grid.ROOT / "sources/controls" / f).read_text(encoding="utf-8")) if q]
        say("", name, "", numbers(code(pages(w)), random.Random(1)))
    H = importlib.import_module("hidden-letters")
    for f in sorted((grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt"))[:3]:
        for way, said in (("A", "first way"), ("B", "second way")):
            say(said, f"fake {f.stem[-1]}, says nothing", "", numbers(code(H.book(f, {p for p in T.DEV if T.CUR[p] == way})[0]), random.Random(1)))
    (grid.ROOT / "meaning/part-codes.tsv").write_text("# written by tools/part-codes.py\n" + "\n".join("\t".join(q) for q in [("way", "text", "choices", "touching", "inside", "far", "different", "once"), *rows]) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

