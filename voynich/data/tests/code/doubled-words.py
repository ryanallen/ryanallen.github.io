"""When a word is on a line twice, do the two copies stand side by side as often as chance gives, or does the writer keep them apart?

    python voynich/tools/doubled-words.py FOLDER     FOLDER as in texts_all.py; fakes from sources/controls
    python voynich/tools/doubled-words.py --self-test

Marco Ponzi counted doubled words on Voynich Ninja (2017 on) and set them beside 378 languages and beside a mixed-up book. Here only lines that have
the same word twice count, and only the order of the words on that line is mixed, so common words and favorite pages make no difference.
side_by_side: of each word's copies on a line, taken one after the other, the share that touch. mixed: the same with each line's words in random order,
40 times. times: one over the other; 1 is chance, under 1 means kept apart. one_between and two_between: the same for copies with one or two words
between them. Texts are laid out on the Voynich's own lines unless they are the Voynich, a fake or a code already laid out that way.
Development pages only. Writes meaning/doubled-words.tsv.
"""
import collections, concurrent.futures as cf, importlib, pathlib, random, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT = pathlib.Path(__file__).resolve().parents[1]
MIX = 40


def gaps(L):
    c, n = [0, 0, 0], 0
    for l in L:
        at = {}
        for i, w in enumerate(l):
            if w in at:
                n += 1
                if i - at[w] < 4:
                    c[i - at[w] - 1] += 1
            at[w] = i
    return c, n


def one(job):
    name, kind, L = job
    L = [l for l in L if len(l) > 2 and len(set(l)) < len(l)]
    c, n = gaps(L)
    if n < 100:
        return None
    r, Z = random.Random(1), []
    for _ in range(MIX):
        Z.append(gaps([r.sample(l, len(l)) for l in L])[0])
    m = np.mean(Z, 0)
    lo, hi = np.percentile([c[0] / max(1, z[0]) for z in Z], [5, 95])
    return name, kind, n, 100 * c[0] / n, 100 * m[0] / n, c[0] / m[0], float(lo), float(hi), c[1] / m[1], c[2] / m[2]


def on_lines(words, shape, most=26000):
    out, i = [], 0
    while i < min(len(words), most):
        for n in shape:
            out.append(words[i:i + n])
            i += n
    return [l for l in out if l]


def main():
    F, J = sys.argv[1], []
    S, M, X = (importlib.import_module(k) for k in ("same-company", "middles", "more-texts"))
    shape = [len(l["w"]) for l in T.copy("ZL")]
    flat = lambda P: [w for p in P for l in p for w in l]
    for c in ("ZL", "IT", "RF"):
        L = T.copy(c)
        J.append((f"Voynich {c}", "Voynich", [l["w"] for l in L]))
        for way in "AB":
            J.append((f"Voynich {c}, way {way}", "Voynich", [l["w"] for l in L if T.CUR.get(l["page"]) == way]))
    for d in (T.ud(F), T.bible(F), T.rem(F)):
        J += [(k, "language", on_lines(flat(v), shape)) for k, v in d.items()]
    prose, verse, words = X.tibetan()
    J += [("Tibetan prose, a syllable as a word", "language", on_lines(prose, shape)), ("Tibetan, words", "language", on_lines(words, shape))]
    J += [("Dee and Kelley's Loagaeth", "made-up words", on_lines(flat(X.loagaeth()[0]), shape))]
    for k in ("Bible, German", "Bible, Latin", "Bible, Italian"):
        if k in T.bible(F):
            J.append((k + ", each letter a word", "coded book", on_lines([c for w in flat(T.bible(F)[k]) for c in T.norm(w)][:60000], shape)))
    for d in ("hid2", "back-full", "first2", "two-back"):
        for f in sorted((ROOT / "sources/controls/hidden" / d).glob("*.txt")):
            k = "coded book" if "letter" in f.stem and "jumbled" not in f.stem else "our fake"
            J.append((f"{d} {f.stem}", k, [l for P in S.coded(f).values() for p in P for l in p]))
    J += [(f"quimqu fake {i + 1}", "fake", [l for p in M.fake(k).values() for l in p]) for i, k in enumerate(M.FAKES)]
    for d in ("timm-schinner", "naibbe"):
        for f in sorted((ROOT / "sources/controls" / d).glob("*.txt")):
            k = "fake" if d == "timm-schinner" else "coded book" if "cipher" in f.stem else "language"
            J.append((f"{d} {f.stem}", k, on_lines(flat(S.plain(f)), shape)))
    with cf.ProcessPoolExecutor(8) as ex:
        R = [x for x in ex.map(one, J) if x]
    order = {"Voynich": 0}
    R.sort(key=lambda x: (order.get(x[1], 1), -x[5] if x[1] != "Voynich" else 0))
    (ROOT / "meaning/doubled-words.tsv").write_text("# written by tools/doubled-words.py\ntext\tkind\tword_twice_on_a_line\tside_by_side\tmixed\ttimes\ttimes_low\ttimes_high\tone_between\ttwo_between\n" + "\n".join("\t".join(f"{v:.3g}" if isinstance(v, float) else str(v) for v in x) for x in R) + "\n", encoding="utf-8", newline="\n")
    for k in ("Voynich", "fake", "our fake", "coded book", "made-up words", "language"):
        v = [x for x in R if x[1] == k]
        print(k, len(v))
        for x in v[:16]:
            print("   ", x[0][:46].ljust(48), x[2], " ".join(f"{a:.2f}" for a in x[3:]))
        if len(v) > 16:
            print("    lowest", [(x[0][:30], round(x[5], 2)) for x in v[-3:]], "middle", round(float(np.median([x[5] for x in v])), 2))


def self_test():
    r = random.Random(0)
    L = [[r.choice("abcdefghijkl") for _ in range(9)] for _ in range(3000)]
    a, b = one(("", "", L)), one(("", "", [sorted(l) for l in L]))
    assert .95 < a[5] < 1.05 and b[3] == 100, (a, b)
    print("self-test: 2 of 2", a[5], b[5])


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main()
