
"""Can a code that builds each word from two parts, each hiding a letter, match the Voynich on everything at once?

    python voynich/tools/part-codes.py FOLDER          FOLDER as in texts_all.py

Every Voynich word (Currier's letters) is cut into a start and an end, at the place where both pieces are commonest (20 rounds of counting and cutting
again). A Bible (Latin, Italian, German) is taken two letters at a time. Each letter has N starts and N ends of its own, drawn by how common they are and never shared
with another letter, so a reader with the book can undo it, and
a word is a start for the first letter and an end for the second. The writer sometimes picks the start that best fits the end of the word before, and
sometimes the end that best fits the start just written, and otherwise either any of the N alike or the ones common in the Voynich more often (favorites); how often is set so that two numbers match the Voynich: the link between touching letters across a space,
and how much a letter gives away the next one inside a word. Nothing is set for the other three: the link between far letters, how many different words there are
in 12,000, and how many are used once. The Naibbe code (Greshko 2025, real Latin, two or one letters a word) is measured the same way, as published.
Links as in far-letters.py, sharing as in line-scramble.py. The mean of three Bibles and two code books. Writes meaning/part-codes.tsv.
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


def kit(P):
    """What the writer needs to copy the habits of the pages P: the numbers to match, the starts and ends with their counts, and what follows what."""
    a, b = cut(collections.Counter(w for page in P for l in page for w in l if len(w) > 1))
    over = likes([(v[-1], w[0]) for page in P for l in page for v, w in zip(l, l[1:])])
    within = likes([(x, y) for page in P for l in page for w in l for x, y in zip(w, w[1:])])
    return numbers(P, random.Random(1)), a, b, over, within


def write(kit, text, n, seed, space, inside, lean=False):
    """text: letters two at a time. A word for each two, in pages, with N starts and N ends for each letter."""
    _, a, b, over, within = kit
    g, r, names = np.random.default_rng(seed), random.Random(seed), sorted({c for q in text for c in q})
    book = []
    for c in (a, b):
        X, p = list(c), np.array(list(c.values()), float)
        drawn = g.choice(len(X), min(n * len(names), len(X)), replace=False, p=p / p.sum())  # one part, one letter, so the reader can undo it
        book.append({x: [X[i] for i in drawn[j::len(names)]] for j, x in enumerate(names)})
    pick = (lambda q, c: r.choices(q, [c[z] for z in q])[0]) if lean else (lambda q, c: r.choice(q))
    out = []
    for at, (x, y) in enumerate(text):
        s, e = book[0][x], book[1][y]
        if at % 8 and r.random() < space:
            v = [over(out[-1][-1], q[0]) for q in s]
            s = [q for q, z in zip(s, v) if z == max(v)]
        s = pick(s, a)
        if r.random() < inside:
            v = [within(s[-1], q[0]) for q in e]
            e = [q for q, z in zip(e, v) if z == max(v)]
        out.append(s + pick(e, b))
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
    P, text, n, seed, lean = job
    return numbers(tuned(kit(P), text, n, seed, lean), random.Random(2))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    T, rows = importlib.import_module("texts_all"), []

    def say(*q):
        rows.append(tuple(map(str, q[:3])) + tuple(f"{x:.3f}" if i in (0, 2) else f"{x:.0f}" for i, x in enumerate(q[3])))
        print(*rows[-1], sep="\t", flush=True)
    code = lambda P: [[[tuple(F.CUR.get(u, "*") for u in grid.currier_signs(w)) for w in l] for l in page] for page in P]
    T.cut.__defaults__ = (60000,)
    B, plain = T.bible(sys.argv[1]), []
    for k in ("Latin", "Italian", "German"):
        s = [c for page in B["Bible, " + k] for l in page for w in l for c in re.sub(r"[\W\d_]", "", w)][:2 * WORDS]
        plain.append([s[i:i + 2] for i in range(0, len(s), 2)])
    for way, said in (("A", "first way"), ("B", "second way")):
        P = code(T.pages([l for l in T.copy("ZL") if l["page"] in T.DEV and T.CUR[l["page"]] == way]))
        K = kit(P)
        say(said, "the Voynich", "", K[0])
        with cf.ProcessPoolExecutor(12) as ex:
            for lean, what in ((False, "any of them alike"), (True, "favorites more often")):
                todo = [(P, text, n, seed, lean) for n in CHOICES for text in plain for seed in range(2)]
                got = list(ex.map(one, todo))
                for i, n in enumerate(CHOICES):
                    say(said, f"a start and an end for each two letters, {what}", n, np.mean(got[6 * i:6 * i + 6], 0))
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

