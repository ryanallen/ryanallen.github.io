"""Does a plant page have a word of its own if near-spellings count as one word?

    python -X utf8 voynich/tools/own-spellings.py          writes meaning/own-spellings.tsv

The follow-up to own-words.py. Two words are near-spellings when one letter added, dropped or swapped turns one into the other. A page
has a word of its own here when a word of five letters or more stands there at least twice, counting near-spellings, and neither it nor
any near-spelling stands on another page of the set. Same pages, chapters and fakes as own-words.py; the mixed-up count deals the
words out to the pages in random order, 100 times, page lengths kept. The fakes are typed in an alphabet that writes some groups of
letters as one, so their words are shorter; the Voynich is counted in that alphabet too, for a fair comparison.
"""
import collections, importlib, pathlib, random, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
O = importlib.import_module("own-words")
T, LS, ROOT = O.T, O.LS, O.ROOT


def families(P):
    """word -> the words of the set one change away or the same"""
    V = {w for p in P for w in p if len(w) >= 4}
    key = collections.defaultdict(set)
    for w in V:
        for i in range(len(w) + 1):
            key[w[:i] + "*" + w[i:]].add(w)
            if i < len(w):
                key[w[:i] + "*" + w[i + 1:]].add(w)
    near = {w: {w} for w in V}
    for g in key.values():
        for w in g:
            near[w] |= g
    return near


def share(P, near):
    where = collections.defaultdict(set)
    for i, p in enumerate(P):
        for w in p:
            where[w].add(i)
    k = 0
    for i, p in enumerate(P):
        n = collections.Counter(p)
        k += any(len(w) >= 5 and sum(n[x] for x in near[w]) > 1 and all(where[x] <= {i} for x in near[w]) for w in n)
    return 100 * k / len(P)


def measure(P, r, rounds=100):
    near, real = families(P), None
    real, bag, S = share(P, near), [w for p in P for w in p], []
    for _ in range(rounds):
        r.shuffle(bag)
        k, Q = 0, []
        for p in P:
            Q.append(bag[k:k + len(p)])
            k += len(p)
        S.append(share(Q, near))
    S.sort()
    return real, st.mean(S), S[int(.975 * len(S))]


def main():
    assert families([["sage", "sages", "sagt", "mint"]])["sage"] == {"sage", "sages", "sagt"}
    assert share([["salbei", "salbey", "x"], ["minze", "y"]], families([["salbei", "salbey", "x"], ["minze", "y"]])) == 50
    r, rows, H = random.Random(9), [], O.plant_pages()
    for name, c in (("The Voynich", "ZL"), ("The Voynich, second typed copy", "IT")):
        for cur, way in (("A", "first way"), ("B", "second way")):
            g = collections.OrderedDict()
            for l in T.copy(c):
                if l["page"] in H and T.CUR[l["page"]] == cur:
                    g.setdefault(l["page"], []).extend(l["w"])
            P = [p for p in g.values() if len(p) >= 30]
            rows.append((f"{name}, plant pages, {way}", P))
            if c == "ZL":
                n = [len(p) for p in P]
                rows += [(f"Book of Nature, {len(P)} chapters cut to the same lengths, set {k + 1}", O.megenberg(n, r, s)) for k, s in enumerate((60, 170, 280))]
                rows += O.herbals(n)
    books = [("The Voynich", LS.SC.voynich("ZL")), ("The Voynich, second typed copy", LS.SC.voynich("IT"))]
    books += [(("quimqu's fake " if "scribe_seed" in f.name else "my fake ") + f.stem[-1], LS.SC.named(f)) for f in LS.FAKES]
    for name, g in books:
        for cur, way in (("A", "first way"), ("B", "second way")):
            P = [["".join(w) for l in g[p] for w in l] for p in g if p in H and p in T.DEV and T.CUR[p] == cur]
            rows.append((f"{name}, in the fakes' alphabet, the same pages, {way}", [p for p in P if len(p) >= 30]))
    with open(ROOT / "meaning/own-spellings.tsv", "w", encoding="utf-8", newline="\n") as o:
        o.write("# written by tools/own-spellings.py\ntext\tpages\tpages with a word of their own, near-spellings counted (%)\tsame, words in random order (%)\ttop of the random range (%)\n")
        for name, P in rows:
            P = [[w for w in p if len(w) >= 4] for p in P]
            q = (name, len(P), *(round(x) for x in measure(P, r)))
            o.write("\t".join(map(str, q)) + "\n")
            print(*q, sep=" | ", flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
