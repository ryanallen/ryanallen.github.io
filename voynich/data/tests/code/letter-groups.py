"""Does the Voynich have vowels, once its strokes are joined into Jorge Stolfi's letter groups? And do its spaces look like they come from a rule?

    python voynich/tools/letter-groups.py FOLDER BOOKS     FOLDER as in texts_all.py; BOOKS: a folder of coded books and fakes (piece-codes.py)

Both are Stolfi's ideas of 23 July 1998, on the mailing list: run B. V. Sukhotin's vowel finder and the letter entropy with the parts of his word
pattern as the letters, and see if spaces put in by the letters on each side would give far more very short words than the Voynich has.

Stolfi's parts (his Note 017, March 1998): k t p f and their benched forms, with an e after or not; ch sh ee, with an e after or not; d r l g m n s with up
to three i before; o, a, y and q alone. Anything left over is a letter of its own.

vowels      the letters Sukhotin's method calls vowels: it takes vowels and consonants to stand next to each other more than to themselves
share       how much of the text they are
mixed       of neighboring letters inside words, how many are one vowel and one consonant, less the same with each word's letters jumbled
none        words with no vowel at all
steady      share of the text whose letters are called the same in the first half and in the second
neighbor    how much the letter after a vowel says about which vowel it is (0: nothing, 1: everything), less the same with the vowels mixed up
next        bits needed to guess a letter from the one before it, spaces counted as a letter
The first 8,000 words of each text; the Voynich and the fakes in each way of writing apart. Writes meaning/letter-groups.tsv.

Spaces: for every pair of letters, how often a space falls between them in the real text. Then all spaces are taken out and put back at those odds, 20
times. Writes meaning/spaces-by-rule.tsv: how many words of each length come out, and how far that is from the real lengths (share of words that would have to change length).
"""
import collections, importlib, math, pathlib, random, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT, SIZE = T.grid.ROOT, 8000
LC, H = importlib.import_module("line-code"), importlib.import_module("hidden-letters")
PARTS = re.compile(r"c[ktpf]he?|[ktpf]e?|(?:ch|sh|ee)e?|i{0,3}[drlgmns]|.")
SPLIT = {"strokes as typed": list, "ch and benches joined": lambda w: list(LC.voynich(w)), "Stolfi’s groups": PARTS.findall}


def sukhotin(W):
    pairs = collections.Counter()
    for w in W:
        for a, b in zip(w, w[1:]):
            if a != b:
                pairs[a, b] += 1
                pairs[b, a] += 1
    left = collections.Counter()
    for (a, _), k in pairs.items():
        left[a] += k
    vowels = []
    while left and (top := max(left, key=lambda x: (left[x], x))) and left[top] > 0:
        vowels.append(top)
        del left[top]
        for x in left:
            left[x] -= 2 * pairs[x, top]
    return vowels


def tells(rows):
    n, ab, a, b = len(rows), collections.Counter(rows), collections.Counter(x for x, _ in rows), collections.Counter(y for _, y in rows)
    H_ = -sum(v / n * math.log2(v / n) for v in a.values())
    return sum(v / n * math.log2(v * n / a[x] / b[y]) for (x, y), v in ab.items()) / H_ if H_ else 0


def measure(W):
    r = random.Random(1)
    c = collections.Counter(x for w in W for x in w)
    v = sukhotin(W)
    V = set(v)
    mix = lambda q: st.mean((x in V) != (y in V) for w in q for x, y in zip(w, w[1:]))
    jumbled = [mix([r.sample(w, len(w)) for w in W]) for _ in range(5)]
    half = [set(sukhotin(q)) for q in (W[:len(W) // 2], W[len(W) // 2:])]
    rows = [(x, y) for w in W for x, y in zip(w, [*w[1:], " "]) if x in V]
    who = [x for x, _ in rows]
    loose = []
    for _ in range(5):
        r.shuffle(who)
        loose.append(tells(list(zip(who, [y for _, y in rows]))))
    s = [x for w in W for x in [*w, " "]]
    two, one = collections.Counter(zip(s, s[1:])), collections.Counter(s[:-1])
    nxt = -sum(k / (len(s) - 1) * math.log2(k / one[a]) for (a, _), k in two.items())
    n = sum(c.values())
    return dict(letters=sum(k > n / 1000 for k in c.values()), vowels=" ".join(sorted((x for x in v if c[x] > n / 200), key=lambda x: -c[x])), share=100 * sum(c[x] for x in V) / n, mixed=100 * (mix(W) - st.mean(jumbled)),
                none=100 * st.mean(not V & set(w) for w in W), steady=100 * sum(k for x, k in c.items() if (x in half[0]) == (x in half[1])) / n, neighbor=tells(rows) - st.mean(loose), next=nxt)


def spaces(L):
    """The lengths of the words, and of the words when a rule about the two letters at each gap puts the spaces in."""
    c, r = collections.defaultdict(lambda: [0, 0]), random.Random(2)
    for l in L:
        for w in l:
            for a, b in zip(w, w[1:]):
                c[a, b][1] += 1
        for w, z in zip(l, l[1:]):
            c[w[-1], z[0]][0] += 1
            c[w[-1], z[0]][1] += 1
    real, ruled = collections.Counter(len(w) for l in L for w in l), collections.Counter()
    for _ in range(20):
        for l in L:
            s, n = [x for w in l for x in w], 1
            for a, b in zip(s, s[1:]):
                k = c[a, b]
                if r.random() < k[0] / k[1]:
                    ruled[n] += 1
                    n = 0
                n += 1
            ruled[n] += 1
    share = lambda q: [100 * sum(k for x, k in q.items() if min(x, 10) == i) / sum(q.values()) for i in range(1, 11)]
    a, b = share(real), share(ruled)
    return a, b, sum(abs(x - y) for x, y in zip(a, b)) / 2


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    flat = lambda P: [w for p in P for l in p for w in l]
    good = lambda P: [[w for w in l if re.fullmatch("[a-z]+", w)] for p in P for l in p]
    texts, runs = [], ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out"
    for way, say in (("A", "first way"), ("B", "second way")):
        for c, title in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy")):
            texts.append((f"{title}, {say}", "Voynich", good([[l["w"] for l in T.copy(c) if T.CUR[l["page"]] == way]])))
        for f in [*sorted(runs.glob("scribe_seed*.txt")), *sorted(pathlib.Path(sys.argv[2]).glob("*.txt"))]:
            name = f"quimqu's fake {f.stem[-1]}" if "seed" in f.stem else f.stem
            texts.append((f"{name}, {say}", "fake" if "fake" in name else "in a code", good(H.book(f, {p for p in T.DEV if T.CUR[p] == way})[0])))
    real = [(n, "real language", [l for p in P for l in p]) for n, P in T.bible(sys.argv[1]).items()]
    real += [("German, " + n[2:], "German manuscript", [l for p in P for l in p]) for n, P in T.rem(sys.argv[1]).items()]
    rows, gaps = [], []
    for name, kind, L in texts + real:
        L, n = [l for l in L if l], 0
        own = kind not in ("real language", "German manuscript")
        for how, f in (SPLIT if own else {"letters": list}).items():
            W = [f(w) for l in L for w in l][:SIZE]
            rows.append(dict(text=name, kind=kind, letters_are=how, **measure(W)))
            keep, n = [], 0
            for l in L:
                if n < SIZE:
                    keep.append([f(w) for w in l])
                    n += len(l)
            gaps.append((name, kind, how, *spaces(keep)))
    say = lambda v: f"{v:.2f}" if isinstance(v, float) else str(v)
    with open(ROOT / "meaning/letter-groups.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/letter-groups.py\n" + "\t".join(rows[0]) + "\n" + "".join("\t".join(say(v) for v in q.values()) + "\n" for q in rows))
    with open(ROOT / "meaning/spaces-by-rule.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/letter-groups.py\ntext\tkind\tletters_are\tchange\t" + "\t".join(f"{x}{i}" for x in ("real", "rule") for i in range(1, 11)) + "\n")
        for n, k, how, a, b, d in gaps:
            f.write("\t".join([n, k, how, f"{d:.1f}", *(f"{x:.1f}" for x in a + b)]) + "\n")
    for q in rows:
        if q["kind"] == "Voynich" or q["text"] in ("Bible, Latin", "Bible, German", "Bible, Vietnamese", "Bible, Hebrew", "Bible, Italian", "Bible, Arabic") or q["text"].startswith(("my fake 1", "quimqu's fake 1")):
            print(*(say(v) for v in q.values()), sep=" | ")
    for how in ("letters", *SPLIT):
        for kind in ("Voynich", "fake", "in a code", "real language", "German manuscript"):
            Q = [q for q in rows if q["kind"] == kind and q["letters_are"] == how]
            G = [g for g in gaps if g[1] == kind and g[2] == how]
            if Q:
                rng = lambda k: "{:.2f} {:.2f} {:.2f}".format(*(lambda z: (z[0], st.median(z), z[-1]))(sorted(q[k] for q in Q)))
                z = sorted(g[5] for g in G)
                print(f"{how} / {kind} ({len(Q)}), low middle high:", *(f"{k} {rng(k)};" for k in ("share", "mixed", "none", "steady", "neighbor", "next")), f"spaces {z[0]:.1f} {st.median(z):.1f} {z[-1]:.1f}")


if __name__ == "__main__":
    main()
