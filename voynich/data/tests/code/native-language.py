"""Do a scribe's habits show which language they spoke? Letter-blind habits of each Voynich scribe against German, Latin, Italian, French and Czech.

    python voynich/tools/native-language.py FOLDER     FOLDER as in texts_all.py

Every measure would come out the same if each letter were swapped for a sign: how long words are and how much that varies, how even the
letters are at the start, end and whole of words, how well one letter gives the next, how often words repeat, how many are used once, how
often a word looks like one just before it. Each is taken on 1,500 words in a row. Learned on the Bible in the five languages, then tried on
other books whose language is known: if it fails there, it can't name a scribe's language. Then the five scribes (Lisa Fagin Davis's), and
quimqu's fakes, which have no native language. Far: how many times further from its nearest language than the known books usually are.
Writes scribes/native-language.tsv.
"""
import collections, importlib, math, pathlib, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid, texts_all as T
M = importlib.import_module("middles")
S = importlib.import_module("shortened")
N = 1500
LANG = ("German", "Latin", "Italian", "French", "Czech")


def H(c):
    n = sum(c.values())
    return -sum(v / n * math.log2(v / n) for v in c.values())


def habits(w):
    n, L = collections.Counter(w), [len(x) for x in w]
    pairs = collections.Counter(p for x in w for p in zip(x, x[1:] + " "))
    ones = collections.Counter(p[0] for p in pairs.elements())
    long = [x for x in w if len(x) > 3]
    return [st.mean(L), st.pstdev(L), H(collections.Counter(x[0] for x in w)), H(collections.Counter(x[-1] for x in w)), H(ones), H(pairs) - H(ones), len(n) / len(w),
            sum(v == 1 for v in n.values()) / len(n), sum(v for _, v in n.most_common(10)) / len(w), sum(a == b for a, b in zip(w, w[1:])) / len(w),
            sum(any(M.I.off(u, x) == 1 for u in long[max(0, i - 15):i]) for i, x in enumerate(long)) / max(1, len(long))]


def flat(P):
    return [x for p in P for l in p for x in l]


def cuts(w, most=8):
    k = min(most, len(w) // N)
    return [w[i * (len(w) // k):][:N] for i in range(k)] if k else []


def main():
    F = M.B.F
    bib = {k[7:]: flat(P) for k, P in T.bible(F).items()}
    train = [(g, habits(c)) for g in LANG if g in bib for c in cuts(bib[g], 14)]
    print("Bible pieces:", dict(collections.Counter(g for g, _ in train)))
    known = [("German", k, flat(P)) for k, P in list(T.rem(F).items())[:40]]
    known += [("German", "cookbook " + k, flat(P)) for k, P in S.german(False).items()]
    known += [("Latin", k, flat(P)) for k, P in S.latin(False).items() if sum(len(l) for p in P for l in p) >= N]
    for g, d in (("French", "french-menagier"), ("Czech", "czech-dalimil"), ("German", "german-guter-spise")):
        known.append((g, d, [x for x in (S.signs(y, False) for y in (grid.ROOT / f"sources/corpora/{d}/text.txt").read_text(encoding="utf-8").split()) if x]))
    known = [(g, n, [habits(c) for c in cuts(w, 3)]) for g, n, w in known]
    known = [k for k in known if k[2]]
    everything = [v for _, v in train] + [v for k in known for v in k[2]]
    mu, sd = [st.mean(c) for c in zip(*everything)], [st.pstdev(c) or 1 for c in zip(*everything)]
    z = lambda v: [(a - m) / s for a, m, s in zip(v, mu, sd)]

    def centers(rows):
        return {g: [st.mean(c) for c in zip(*(z(v) for h, v in rows if h == g))] for g in {h for h, _ in rows}}

    def nearest(v, C):
        return sorted((math.dist(z(v), c), g) for g, c in C.items())
    C = centers(train)
    print("\nlearned on the Bible, tried on other books (pieces named right):")
    for g in LANG:
        r = [nearest(v, C)[0][1] for h, _, V in known if h == g for v in V]
        if r:
            print("  ", g, f"{sum(x == g for x in r)}/{len(r)}", dict(collections.Counter(r)))
    print("learned on Bible and all other books, each book tried with itself left out:")
    right, tot, usual = collections.Counter(), collections.Counter(), []
    for i, (g, n, V) in enumerate(known):
        D = centers(train + [(h, v) for j, (h, _, W) in enumerate(known) if j != i for v in W])
        for v in V:
            q = nearest(v, D)
            right[g] += q[0][1] == g
            tot[g] += 1
            usual.append(q[0][0])
    print("  ", {g: f"{right[g]}/{tot[g]}" for g in tot})
    D, mid = centers(train + [(h, v) for h, _, V in known for v in V]), st.median(usual)
    print(f"usual distance of a known book from its nearest language {mid:.2f}, highest {max(usual):.2f}")
    who = {}
    for l in (grid.ROOT / "scribes/clusters.tsv").read_text(encoding="utf-8").splitlines():
        if l[:1] == "f":
            r = l.split("\t")
            who[r[0]] = r[12]
    rows = []
    for name, g in [("ZL", M.voy("ZL")), ("IT", M.voy("IT"))] + [(f"fake {i + 1}", M.fake(k)) for i, k in enumerate(M.FAKES[:3])]:
        for s in "12345":
            w = [x for k, P in g.items() if who.get(k) == s for l in P for x in l]
            q = [nearest(habits(c), D) for c in cuts(w)]
            if q:
                n = collections.Counter(x[0][1] for x in q)
                far, gap = st.mean(x[0][0] for x in q) / mid, st.mean(x[1][0] - x[0][0] for x in q)
                rows.append([name, s, str(len(w)), " ".join(f"{a}:{b}" for a, b in n.most_common()), f"{far:.2f}", f"{gap:.2f}"])
                print(name.ljust(8), "scribe", s, len(w), "words, nearest", dict(n), f"| {far:.1f} times as far as a known book | second language only {gap:.2f} further")
            else:
                print(name.ljust(8), "scribe", s, len(w), "words: too few")
    (grid.ROOT / "scribes/native-language.tsv").write_text("# written by tools/native-language.py\ntext\tscribe\twords\tnearest\tfar\tgap_to_second\n" + "\n".join("\t".join(r) for r in rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
