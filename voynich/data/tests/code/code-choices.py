
"""If the Voynich is a code, how many ways to write each thing did the writer need?

    python voynich/tools/code-choices.py FOLDER          FOLDER as in texts_all.py

In the Voynich the end of a word is linked to the start of the next. A code has that link only if the writer can pick, from several ways to write
the same letter, syllable or word, the one that fits the word before. Here each letter, each pair of letters or each word of a Bible (Latin, Italian,
German) gets N Voynich words, drawn by how common they are. When the writer cares, the pick is the one of the N whose first letter follows the last
letter of the word before most eagerly in the real Voynich (its chance there over its chance anywhere); otherwise it is any of the N. How often the writer cares is
set so the touching letters are linked as strongly as in the Voynich (halving the range eight times), and then the far letters, which nothing was set for, are the test:
too strong a link there means a code with so few choices still shows what it hides. Pages of each way of writing apart. Links are measured as in
far-letters.py, 6,000 pairs, three Bibles times three code books: the mean, the lowest and the highest. Writes meaning/code-choices.tsv.
"""
import collections, importlib, math, pathlib, random, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
F = importlib.import_module("firth-parts")
CHOICES = (1, 2, 3, 4, 5, 7, 10, 20, 50)


def link(pages, r, i=-1, j=0, n=3):
    P = [(p, a, b) for p, page in enumerate(pages) for l in page for a, b in zip(l, l[1:]) if len(a) > 1 and len(b) > 1 and a != b]
    return np.mean([F.told([(p, a[i], b[j]) for p, a, b in r.sample(P, min(6000, len(P)))], r) for _ in range(n)])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    T, rows = importlib.import_module("texts_all"), []
    T.cut.__defaults__ = (60000,)
    B = T.bible(sys.argv[1])
    plain = {}
    for k in ("Latin", "Italian", "German"):
        ws = [w for page in B["Bible, " + k] for l in page for w in l]
        s = [c for w in ws for c in re.sub(r"[\W\d_]", "", w)]
        plain[k] = {"letter": s[:12000], "pair of letters": [a + b for a, b in zip(s[:24000:2], s[1:24000:2])], "word": ws[:12000]}
    for way, said in (("A", "first way"), ("B", "second way")):
        P = [[[tuple(F.CUR.get(u, "*") for u in grid.currier_signs(w)) for w in l] for l in page] for page in T.pages([l for l in T.copy("ZL") if l["page"] in T.DEV and T.CUR[l["page"]] == way])]
        r = random.Random(4)
        goal = link(P, r)
        rows.append((said, "the Voynich", "", "", f"{goal:.3f}", f"{link(P, r, 0, -1):.3f}", "", ""))
        print(*rows[-1], sep="\t")
        words = collections.Counter(w for page in P for l in page for w in l if len(w) > 1)
        both, last, first = collections.Counter(), collections.Counter(), collections.Counter()
        for page in P:
            for l in page:
                for a, b in zip(l, l[1:]):
                    both[a[-1], b[0]] += 1
                    last[a[-1]] += 1
                    first[b[0]] += 1
        n = sum(first.values())
        likes = {(x, y): math.log((both[x, y] + .5 * first[y] / n) / (last[x] + .5) / (first[y] / n)) for x in {w[-1] for w in words} for y in {w[0] for w in words} if first[y]}
        names, weight = list(words), np.array([words[w] for w in words], float)
        weight /= weight.sum()
        def write(k, unit, N, seed, care):
            g, r = np.random.default_rng(seed), random.Random(seed)
            book = {u: [names[i] for i in g.choice(len(names), N, replace=False, p=weight)] for u in sorted(set(plain[k][unit]))}
            out = []
            for at, u in enumerate(plain[k][unit]):
                c = book[u]
                if at % 8 and r.random() < care:
                    s = [likes.get((out[-1][-1], w[0]), -9) for w in c]
                    c = [w for w, x in zip(c, s) if x == max(s)]
                out.append(r.choice(c))
            L = [out[i:i + 8] for i in range(0, len(out), 8)]
            return [L[i:i + 23] for i in range(0, len(L), 23)]
        for unit in ("letter", "pair of letters", "word"):
            for N in CHOICES:
                got, cares = [], []
                for k in plain:
                    for seed in range(3):
                        lo, hi = 0, 1
                        for _ in range(8 if N > 1 else 0):
                            care = (lo + hi) / 2
                            lo, hi = (care, hi) if link(write(k, unit, N, seed, care), random.Random(1), n=1) < goal else (lo, care)
                        cares.append((lo + hi) / 2 if N > 1 else 0)
                        pages = write(k, unit, N, seed, cares[-1])
                        got.append((link(pages, random.Random(2)), link(pages, random.Random(3), 0, -1)))
                far = [x for _, x in got]
                rows.append((said, unit, str(N), f"{100 * np.mean(cares):.0f}" if N > 1 else "", f"{np.mean([x for x, _ in got]):.3f}", f"{np.mean(far):.3f}", f"{min(far):.3f}", f"{max(far):.3f}"))
                print(*rows[-1], sep="\t", flush=True)
    (grid.ROOT / "meaning/code-choices.tsv").write_text("# written by tools/code-choices.py\n" + "\n".join("\t".join(q) for q in [("way", "unit", "choices", "cares", "touching", "far", "far_lowest", "far_highest"), *rows]) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

