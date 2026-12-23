"""Does each Voynich word hide one letter? A second way to look, by which words stand beside which. No language is assumed.

    python voynich/tools/words-sort.py BOOKS      BOOKS: sources/controls/hidden, the books from piece-codes.py and hidden-part.py with keys.json

The same sorter as parts-sort.py, on whole words. If a word stands for a letter, words for the same letter are followed by the same words and come
after the same words. What the spelling habit explains is taken out first: a word is expected after another as often as it comes after that word's
last sign. What is left over sorts the words into GROUPS groups. Pages written the second way, as in hidden-letters.py.

score: on pages kept back (every fifth page, five times over), how much the group of the word before helps guess a word, in bits a word, over
knowing the last sign before it. found: for hidden messages, the share of what the letters could tell that the groups tell, on the words that carry
a letter, less the same with the words dealt into groups of the same sizes at random. Writes meaning/words-sort.tsv.
"""
import collections, concurrent.futures as cf, importlib, json, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
S, H = importlib.import_module("parts-sort"), importlib.import_module("hidden-letters")
GROUPS, ROUNDS = 24, 3


def table(lines, ids):
    T = np.zeros((len(ids) + 1, len(ids) + 1))  # word 0 is every rare word
    for l in lines:
        for a, b in zip(l, l[1:]):
            T[ids.get(a, 0), ids.get(b, 0)] += 1
    return T


def sort(T, last, k):
    E = S.expected(T, last)[0]
    R, w = S.left(T, E), T.sum(1) + T.sum(0) + 1
    U, s, _ = np.linalg.svd(np.hstack([R, R.T]) / np.sqrt(w)[:, None], full_matrices=False)
    g = S.best(U[:, :k] * s[:k], k, w)
    for _ in range(ROUNDS):
        G = np.eye(k)[g]
        g = S.best(np.hstack([S.left(T @ G, E @ G), S.left(T.T @ G, E.T @ G)]) / np.sqrt(w)[:, None], k, w)
    return g


def one(job):
    name, P, key = job
    lines = [(p, l) for p, page in enumerate(P) for l in page if l]
    score = []
    for fold in range(5):
        seen = collections.Counter(w for p, l in lines if p % 5 != fold for w in l)
        ids = {w: i + 1 for i, w in enumerate(sorted(w for w, c in seen.items() if c >= 3))}
        last = ["?"] + [w[-1] for w in ids]
        T = table([l for p, l in lines if p % 5 != fold], ids)
        g = sort(T, last, GROUPS)
        pairs = [(ids.get(a, 0), ids.get(b, 0)) for p, l in lines if p % 5 == fold for a, b in zip(l, l[1:])]
        score.append(S.gain(T, last, g, g, GROUPS, pairs) / len(pairs))
    found = ""
    if key:
        flat = [w for _, l in lines for w in l]
        assert len(flat) == len(key), (name, len(flat), len(key))
        ids = {w: i + 1 for i, w in enumerate(sorted(set(flat)))}
        g = sort(table([l for _, l in lines], ids), ["?"] + [w[-1] for w in ids], GROUPS)
        said = [(w, k) for w, k in zip(flat, key) if k != "-"]
        tell = lambda g: H.told([int(g[ids[w]]) for w, _ in said], [k for _, k in said])
        r = np.random.default_rng(1)
        found = f"{tell(g) - np.mean([tell(r.permutation(g)) for _ in range(5)]):.3f}"
    return name, f"{np.mean(score):.4f}", f"{np.std(score):.4f}", found


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    T, books = importlib.import_module("texts_all"), pathlib.Path(sys.argv[1])
    dev = {p for p in T.DEV if T.CUR[p] == "B"}
    jobs = [("Voynich", T.pages([l for l in T.copy("ZL") if l["page"] in dev]), None), ("Voynich, second typed copy", T.pages([l for l in T.copy("IT") if l["page"] in dev]), None)]
    jobs += [("quimqu's fake " + f.stem[-1], *H.book(f, dev)) for f in sorted((grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt"))]
    for d in ("hid2", "hid", "hid3"):
        for n, k in json.loads((books / d / "keys.json").read_text(encoding="utf-8")).items():
            if n not in [j[0] for j in jobs] and (k or n.startswith("my fake")):
                jobs.append((n, *H.book(books / d / f"{n}.txt", dev, k)))
    out, rows = grid.ROOT / "meaning/words-sort.tsv", []
    with cf.ProcessPoolExecutor(8) as ex:
        for q in ex.map(one, jobs):
            rows.append(q)
            print(*q, sep="\t", flush=True)
    out.write_text("# written by tools/words-sort.py\n" + "\n".join("\t".join(q) for q in [("text", "score", "spread", "found"), *rows]) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
