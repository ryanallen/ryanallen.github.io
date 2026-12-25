"""The note on f. 116v has two Voynich words side by side, aror sheey, and Jorge Stolfi (1998) and Anton (2016) pointed out the same two on f. 104r.
How often does a pair like that turn up twice?

    python -X utf8 voynich/tools/note-pair.py          writes meaning/note-pair.tsv

A pair like that: a rare word (3 to 7 uses) and then a word 0.6 to 1.5 times as common as sheey, side by side in a line. For each such
pair on the working pages, does the same pair stand anywhere else on them? Beside it: every pair, and the same pairs after the words
of each line are put in random order (200 times). Both typed copies. f. 116v and the 40 saved pages (f. 104r is one) are not opened.
"""
import collections, importlib, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
T = importlib.import_module("texts_all")
ROOT = pathlib.Path(__file__).resolve().parents[1]


def count(lines, like):
    P = [x for w in lines for x in zip(w, w[1:])]
    C = collections.Counter(P)
    q = [x for x in P if like(*x)]
    return len(q), sum(C[x] > 1 for x in q)


def main():
    rows = []
    for name, c in (("The Voynich, first typed copy", "ZL"), ("The Voynich, second typed copy", "IT")):
        L = [l["w"] for l in T.copy(c) if l["page"] in set(T.DEV) and l["page"] != "f116v"]
        n = collections.Counter(w for w in sum(L, []))
        like = lambda a, b: 3 <= n[a] <= 7 and .6 * n["sheey"] <= n[b] <= 1.5 * n["sheey"]
        k, h = count(L, like)
        rows.append((name, "a rare word, then one about as common as sheey", k, h, round(100 * h / k, 1)))
        r, K, H = random.Random(3), 0, 0
        for _ in range(200):
            k, h = count([r.sample(w, len(w)) for w in L], like)
            K, H = K + k, H + h
        rows.append((name + ", each line's words in random order", "a rare word, then one about as common as sheey", round(K / 200), round(H / 200), round(100 * H / K, 1)))
        k, h = count(L, lambda a, b: True)
        rows.append((name, "any two words side by side", k, h, round(100 * h / k, 1)))
    with open(ROOT / "meaning/note-pair.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/note-pair.py\ntext\tkind of pair\tpairs\tfound again elsewhere\tfound again (%)\n")
        f.writelines("\t".join(map(str, q)) + "\n" for q in rows)
    for q in rows:
        print(*q, sep=" | ")


if __name__ == "__main__":
    main()
