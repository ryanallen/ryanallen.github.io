"""When two words differ in one letter, is that letter picked by the word, or as if by a coin that doesn't care which word it is?

    python voynich/tools/steady-swaps.py FOLDER BOOKS     FOLDER as in texts_all.py; BOOKS: a folder of coded books and fakes (piece-codes.py)

Robert Firth saw in January 1992 (his note 9) that sh stands where ch could in about 30% of cases, in one common word after another, and had no
explanation. In a real language bat and cat are different words, so how often each comes has nothing to do with the other: the share of b
against c is different for every rest of a word (-at, -all, -ut).

For each pair of letters and each place (first letter, last letter, inside): every rest of a word that comes with either letter 10 times or more. The
share of the second letter is measured for each rest, and how much the shares differ once counting luck is taken off (DerSimonian and Laird's
moment estimate). uneven = that spread squared over share x (1 - share): 0 when every word has the same share, 1 when each word takes only one of
the two letters. Pairs need 8 rests or more, and a share between 10% and 90%. The first 14,000 words of each text; Voynich: each way of writing
apart; ch, sh and the crossed tall letters are one letter each. As a check, a Latin Bible
where every u or v is picked by a coin toss: that pair has to come out at 0. Writes meaning/steady-swaps.tsv (every pair) and meaning/steady-swaps-ch-sh.tsv
(every word with ch or sh first).

Then the same on 5,334 words of every text, the length of Dee and Kelley's Liber Loagaeth (1583), the one long text we have that a person made up;
with it, two ways real words could look the same: Latin spelled so loosely that six pairs of letters are each a coin toss, and Latin in a simple code
where each of the ten commonest letters has two signs to pick from. Rests that come 5 times or more, pairs with 6 rests or more. Longer texts are cut into up to four stretches from different places and averaged.
Writes meaning/steady-swaps-short.tsv: pairs of letters, how many come out under 0.05, the lowest and the middle.
"""
import collections, concurrent.futures as cf, importlib, pathlib, random, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT, SIZE, LEAST, RESTS = T.grid.ROOT, 14000, 10, 8
LC, H = importlib.import_module("line-code"), importlib.import_module("hidden-letters")
SAY = {"C": "ch", "S": "sh", "T": "cth", "K": "ckh", "P": "cph", "F": "cfh"}


def uneven(pairs):
    n = [a + b for a, b in pairs]
    N, share = sum(n), sum(b for _, b in pairs) / sum(n)
    if not .1 <= share <= .9:
        return None
    Q = sum(k * (b / k - share) ** 2 for k, (_, b) in zip(n, pairs)) / (share * (1 - share))
    return share, max(0, (Q - len(pairs) + 1) / (N - sum(k * k for k in n) / N))


def swaps(job):
    name, kind, W = job
    c, g = collections.Counter(W[:SIZE]), {p: collections.defaultdict(collections.Counter) for p in ("first", "last", "inside")}
    for w, k in c.items():
        if len(w) > 1:
            g["first"][w[1:]][w[0]] += k
            g["last"][w[:-1]][w[-1]] += k
        for i in range(1, len(w) - 1):
            g["inside"][w[:i] + "_" + w[i + 1:]][w[i]] += k
    top = [x for x, _ in collections.Counter(x for w in W[:SIZE] for x in w).most_common(18)]
    out = []
    for place, G in g.items():
        for i, a in enumerate(top):
            for b in top[i + 1:]:
                s = [(v[a], v[b]) for v in G.values() if v[a] + v[b] >= LEAST]
                if len(s) >= RESTS and (u := uneven(s)):
                    out.append((name, kind, place, a, b, len(s), sum(map(sum, s)), *u))
    return out


def short(job):
    global LEAST, RESTS, SIZE
    LEAST, RESTS, SIZE = 5, 6, 10 ** 9
    name, kind, W, n = job
    k = min(4, len(W) // n)
    at = [round(i * (len(W) - n) / max(1, k - 1)) for i in range(k)]
    out = []
    for a in at:
        q = [x[-1] for x in swaps((name, kind, W[a:a + n]))]
        if q:
            out.append((len(q), sum(x < .05 for x in q), 100 * sum(x < .05 for x in q) / len(q), min(q), st.median(q)))
    return (name, kind, len(out), *(st.mean(x) for x in zip(*out))) if out else None


def shorts(jobs, ex):
    X, M = importlib.import_module("more-texts"), importlib.import_module("meaning").texts()
    flat = lambda r: [r] if isinstance(r, str) else [w for x in r for w in flat(x)]
    prose, _, words = X.tibetan()
    run, grids = X.loagaeth()
    made = flat(run) + flat(grids)
    jobs = jobs + [("Liber Loagaeth, 1583", "made up by a person", made), ("Tibetan, in syllables", "real language", flat(prose)), ("Tibetan, in words", "real language", words)]
    la, coin = flat(M["latin-macer"][1]), random.Random(6)
    loose = {x: p for p in ("uv", "iy", "ck", "sz", "bp", "dt") for x in p}
    two = {x: x + x.upper() for x, _ in collections.Counter(x for w in la for x in w).most_common(10)}
    jobs += [(n, "coin toss", ["".join(coin.choice(D.get(x, x)) for x in w) for w in la]) for n, D in (("Latin, spelled very loosely", loose), ("Latin in a code, two signs a letter", two))]
    jobs += [(n, {"language": "old book", "method": "fake or code"}[k], flat(P)) for n, (k, P) in M.items() if k in ("language", "method")]
    R = [q for q in ex.map(short, [(*j, len(made)) for j in jobs if len(j[2]) >= len(made)]) if q]
    R.sort(key=lambda q: -q[5])
    with open(ROOT / "meaning/steady-swaps-short.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/steady-swaps.py\ntext\tkind\tstretches\tpairs\tunder\tunder_share\tlowest\tmiddle\n")
        for q in R:
            f.write(f"{q[0]}\t{q[1]}\t{q[2]}\t{q[3]:.0f}\t{q[4]:.1f}\t{q[5]:.1f}\t{q[6]:.3f}\t{q[7]:.2f}\n")
    print(len(made), "words each")
    for kind in dict.fromkeys(q[1] for q in R):
        L = [q for q in R if q[1] == kind]
        print(kind, len(L), "texts | share under 0.05: top", [(q[0][:30], round(q[5], 1)) for q in L[:6]], "middle", round(st.median(q[5] for q in L), 1), "| any at all:", sum(q[4] > 0 for q in L), "| middle score", round(st.median(q[7] for q in L), 2))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    flat = lambda P: [w for p in P for l in p for w in l]
    jobs, voy = [], {}
    for c, title in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy")):
        for way, say in (("A", "first way"), ("B", "second way")):
            voy[f"{title}, {say}"] = [LC.voynich(w) for l in T.copy(c) if T.CUR[l["page"]] == way for w in l["w"]]
    jobs += [(n, "Voynich", W) for n, W in voy.items()]
    runs = ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out"
    for f in [*sorted(runs.glob("scribe_seed*.txt")), *sorted(pathlib.Path(sys.argv[2]).glob("*.txt"))]:
        name = f"quimqu's fake {f.stem[-1]}" if "seed" in f.stem else f.stem
        for way, say in (("A", "first way"), ("B", "second way")):
            P, _ = H.book(f, {p for p in T.DEV if T.CUR[p] == way})
            jobs.append((f"{name}, {say}", "fake" if "fake" in name else "in a code", [LC.voynich(w) for w in flat(P)]))
    jobs += [(n, "real language", flat(P)) for n, P in T.bible(sys.argv[1]).items()]
    coin = random.Random(1)
    jobs.append(("Latin Bible, u or v by coin toss", "coin toss", ["".join(coin.choice("uv") if x in "uv" else x for x in w) for w in flat(T.bible(sys.argv[1])["Bible, Latin"])]))
    jobs += [("German, " + n[2:], "German manuscript", flat(P)) for n, P in T.rem(sys.argv[1]).items()]
    with cf.ProcessPoolExecutor(8) as ex:
        R = [q for r in ex.map(swaps, jobs) for q in r]
        shorts(jobs, ex)
    R.sort(key=lambda q: q[-1])
    show = lambda q: SAY.get(q, q)
    with open(ROOT / "meaning/steady-swaps.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/steady-swaps.py\ntext\tkind\tplace\tone\tother\trests\twords\tshare\tuneven\n")
        for q in R:
            v = q[1] in ("Voynich", "fake", "in a code")
            f.write("\t".join((q[0], q[1], q[2], show(q[3]) if v else q[3], show(q[4]) if v else q[4], str(q[5]), str(q[6]), f"{q[7]:.2f}", f"{q[8]:.4f}")) + "\n")
    with open(ROOT / "meaning/steady-swaps-ch-sh.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/steady-swaps.py\ntext\trest\tch\tsh\tshare\n")
        for n, W in voy.items():
            g = collections.defaultdict(collections.Counter)
            for w in W[:SIZE]:
                if w[0] in "CS" and len(w) > 1:
                    g[w[1:]][w[0]] += 1
            for k, v in sorted(g.items(), key=lambda t: -sum(t[1].values())):
                if sum(v.values()) >= LEAST:
                    f.write(f"{n}\t-{''.join(show(x) for x in k)}\t{v['C']}\t{v['S']}\t{v['S'] / sum(v.values()):.2f}\n")
    for kind in ("Voynich", "fake", "in a code", "coin toss", "real language", "German manuscript"):
        L = [q for q in R if q[1] == kind]
        texts = {j[0] for j in jobs if j[1] == kind}
        print(f"{kind}: {len(texts)} texts, {len(L)} pairs, middle {st.median(q[-1] for q in L) if L else float('nan'):.3f}, under 0.05: {sum(q[-1] < .05 for q in L)}")
        for q in L[:14 if kind != "Voynich" else 30]:
            print("   ", q[0][:44].ljust(46), q[2].ljust(7), show(q[3]), show(q[4]), "rests", q[5], "words", q[6], f"share {q[7]:.2f} uneven {q[8]:.3f}")
    print("ch and sh, first:", *(f"{q[0]} {q[8]:.3f}" for q in R if q[2] == "first" and {q[3], q[4]} == {"C", "S"}), sep="\n   ")


if __name__ == "__main__":
    main()
