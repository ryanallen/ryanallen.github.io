"""Tibetan and Dee and Kelley's Liber Loagaeth (1583, made-up words) through the same tests as the Voynich. Development pages only.

    python voynich/tools/more-texts.py FOLDER [long]      FOLDER as in texts_all.py

long: how much more often than luck a long word follows a long word, in Loagaeth, the Voynich and every real text, all cut to Loagaeth's length and lines.

Tibetan: sources/corpora/tibetan/repo, github.com/tibetan-nlp/classical-tibetan-corpus. Each syllable is taken as a word, as it is written, and each word too.
Verse is four or more pieces in a row, closed by the upright stroke, with the same number of syllables, 7 or more; its lines are real.
The same verse cut two syllables late is the check that the line ends matter. Prose is laid out in the Voynich's lines. Loagaeth: sources/controls/loagaeth/sl3189.htm, Joseph Peterson's copy; the leaves in words, and the grids whose words are parted by dots.
Writes meaning/more-texts.tsv.
"""
import collections, concurrent.futures as cf, html, importlib, pathlib, random, re, statistics as st, sys, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid, texts_all as T
B = importlib.import_module("best-fake")
I = B.I
TIB = grid.ROOT / "sources/corpora/tibetan/repo/conllu"
LOA = grid.ROOT / "sources/controls/loagaeth/sl3189.htm"


def tibetan():
    prose, verse, words = [], [], []
    for f in ("mila", "marpa", "mdzangs_blun", "bu_ston", "taranatha"):
        toks = [l.split("\t")[1] for l in (TIB / f"{f}.conllu").read_text(encoding="utf-8").splitlines() if l[:1].isdigit()]
        s = "".join(toks)
        seg = [[y for y in re.split("[་༌\\s]+", x) if y] for x in re.split("[།༎༏༐༑༔]+", s)]
        seg = [[re.sub("[^ༀ-ྼ]", "", y) for y in x] for x in seg]
        seg = [[y for y in x if y] for x in seg if x]
        i = 0
        while i < len(seg):
            j = i
            while j < len(seg) and len(seg[j]) == len(seg[i]):
                j += 1
            if j - i >= 4 and len(seg[i]) >= 7:
                verse.append(seg[i:j])
            else:
                prose += [y for x in seg[i:j] for y in x]
            i = j
        words += [w for w in (re.sub("[^ༀ-ྼ་]", "", x).strip("་") for x in toks) if w and not re.fullmatch("[།-༔]+", w)]
    return prose, verse, words


def loagaeth():
    t = LOA.read_text(encoding="latin-1")
    t = re.sub(r"(?s)<(style|script).*?</\1>", "", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?i)<br>|</p>|</tr>|<p[^>]*>", "\n", t)))
    plain = lambda s: "".join(c for c in unicodedata.normalize("NFD", s.lower()) if c.isalpha() and c.isascii())
    grids, run = [], []
    for l in t.splitlines():
        l = l.strip()
        s = re.sub(r"\s*\d+\s*$", "", l)
        x = s.replace(".", " ").split()
        if len(x) > 30 and sum(len(plain(c)) == 1 for c in x) > .9 * len(x):
            if "." in s:
                w = [plain(p) for p in s.split(".")]
                w = [a for a in w if a]
                if len(w) > 4:
                    grids.append(w)
    english = {"the", "of", "is", "in", "this", "see", "and", "that", "read"}
    i = t.find("1. zu-resch")
    for block in re.split(r"\n[ \t]*\n", t[i:]):
        ls = [re.sub(r"^\s*(\.\.\.)?\d+\.\s*(\[[^\]]*\])?", "", l) for l in block.strip().splitlines()]
        w = [[plain(p) for p in l.split()] for l in ls]
        w = [[a for a in l if a] for l in w if l]
        f = [a for l in w for a in l]
        if len(f) >= 20 and len(english & set(f)) < 2 and sum(map(len, f)) > 2 * len(f):
            run.append([l for l in w if len(l) > 1])
    return run, grids


def every(L, n=25):
    return [L[i:i + n] for i in range(0, len(L), n)]


def look(P):
    """Share of words with four letters or more that have one a letter off in the 15 before, and the same with the words mixed up."""
    w = [x for x in I.flat(P) if len(x) > 3][:20000]
    f = lambda v: sum(any(u != x and I.off(u, x) == 1 for u in v[max(0, i - 15):i]) for i, x in enumerate(v)) / max(1, len(v))
    return f(w), f(random.Random(2).sample(w, len(w)))


def guess(P):
    c, n = collections.defaultdict(collections.Counter), 0
    for w in I.flat(P)[:20000]:
        for a, b in zip(w, w[1:] + " "):
            c[a][b] += 1
            n += 1
    return sum(max(v.values()) for v in c.values()) / n


def front_letter(P):
    """The first letter that comes and goes on most words, how many words, and how much the word before decides it (bits less chance)."""
    n = collections.Counter(I.flat(P))
    best = max({w[0] for w in n}, key=lambda c: sum(n[w] >= 5 and n.get(c + w, 0) >= 5 for w in n))
    both = {w for w in n if n[w] >= 5 and n.get(best + w, 0) >= 5}
    g = collections.defaultdict(list)
    for a, b in I.adjacent(P):
        if b in both or b[0] == best and b[1:] in both:
            g[b if b in both else b[1:]].append((a[-1], b not in both))
    N = sum(map(len, g.values())) or 1
    r = random.Random(3)
    f = lambda s: sum(len(v) / N * I.J.mi(list(zip([a for a, _ in v], r.sample([b for _, b in v], len(v)) if s else [b for _, b in v]))) for v in g.values())
    return best, len(both), f(0) - st.mean(f(1) for _ in range(30))


def one(job):
    name, P, real_lines = job
    r = random.Random(1)
    a = I.J.tie([(a[-1], b[0]) for a, b in I.adjacent(P)], r)
    x = I.J.tie([(a[-1][-1], b[0][0]) for p in P for a, b in zip(p, p[1:])], r) if real_lines else ""
    ln, m, _ = I.over(lambda Q: I.W.cor([(len(u), len(v)) for u, v in I.adjacent(Q) if I.off(u, v) > 1]), P, 10)
    big = sum(len(l) for p in P for l in p)
    rep = st.mean(B.replication(P, seed=s)[0] for s in (1, 2)) if big > 9000 else ""
    la, lm = look(P)
    fl = front_letter(P)
    return dict(text=name, words=big, different=len(set(I.flat(P))), letters_a_word=st.mean(map(len, I.flat(P))), link=a, over_line=x, long_near_long=ln - m, pairs_share_line=rep,
                look_alike=la, look_alike_mixed=lm, guess_next=guess(P), front_letter=fl[0], front_words=fl[1], front_link=fl[2])


def main():
    prose, verse, words = tibetan()
    run, grids = loagaeth()
    V = T.pages(T.copy("ZL"))
    shape = [[len(l) for l in p] for p in V]
    print("Tibetan prose syllables", len(prose), "| verse lines", sum(map(len, verse)), "in", len(verse), "| Loagaeth leaves in words", sum(len(l) for p in run for l in p), "grids with words", sum(map(len, grids)))
    print("   Loagaeth:", run[0][:2], run[-1][:2], grids[:1])
    late = []
    for p in verse:
        n, w = len(p[0]), [x for l in p for x in l][2:]
        late.append([w[i:i + n] for i in range(0, len(w) - n + 1, n)])
    jobs = [("The Voynich", V, True), ("quimqu fake 1", B.read("scribe_seed1")[0], True),
            ("Tibetan prose, syllables", B.layout(prose[:26000], shape), False), ("Tibetan prose, words", B.layout(words[:26000], shape), False),
            ("Tibetan verse, syllables", verse, True), ("Tibetan verse, cut two syllables late", late, True)]
    jobs += [("Loagaeth, leaves in words", run, True), ("Loagaeth, grids", every(grids), True), ("Loagaeth, both", run + every(grids), True)]
    jobs = [j for j in jobs if sum(len(l) for p in j[1] for l in p) > 500]
    with cf.ProcessPoolExecutor(8) as ex:
        R = list(ex.map(one, jobs))
    f = lambda v: f"{v:.3f}" if isinstance(v, float) else str(v)
    (grid.ROOT / "meaning/more-texts.tsv").write_text("# written by tools/more-texts.py\n" + "\t".join(R[0]) + "\n" + "\n".join("\t".join(map(f, r.values())) for r in R) + "\n", encoding="utf-8")
    for r in R:
        print(" | ".join(f"{k} {f(v)}" for k, v in r.items()))


def follow(P):
    """Long is more letters than the text's middle word. Neighbors that are the same or a letter apart are left out."""
    m = st.median(map(len, I.flat(P)))
    v = [len(b) > m for a, b in I.adjacent(P) if len(a) > m and I.off(a, b) > 1]
    return sum(v) / max(1, len(v))


def long_one(job):
    x, m, hi = I.over(follow, job[1], 200)
    return job[0], x / m - 1, hi / m - 1


def long():
    run, _ = loagaeth()
    shape = [[len(l) for l in p] for p in run]
    N = sum(map(sum, shape))
    V = I.flat(I.VOY["ZL"])
    jobs = [("Loagaeth", run), ("Loagaeth, first half", run[:len(run) // 2]), ("Loagaeth, second half", run[len(run) // 2:]), ("The Voynich, all of it", I.VOY["ZL"]), ("The Voynich, all of it, Takahashi", I.VOY["IT"])]
    jobs += [(f"The Voynich, part {k + 1}", B.layout(V[k * 6000:k * 6000 + N], shape)) for k in range(4)]
    n = len(jobs)
    jobs += [(k, B.layout(I.flat(P)[2000:2000 + N], shape)) for k, P in I.real_texts().items() if len(I.flat(P)) > 2000 + N]
    with cf.ProcessPoolExecutor(12) as ex:
        R = list(ex.map(long_one, jobs))
    (grid.ROOT / "meaning/more-texts-long.tsv").write_text("# written by tools/more-texts.py long: how much more often than luck a long word follows a long word, and the highest of 200 chance runs\ntext\tmore\thighest_chance\n" + "\n".join(f"{a}\t{b:.4f}\t{c:.4f}" for a, b, c in R) + "\n", encoding="utf-8")
    for a, b, c in R[:n]:
        print(a.ljust(36), f"{b:+.1%} (luck up to {c:+.1%})")
    q = sorted(((b, a) for a, b, _ in R[n:]), reverse=True)
    print(len(q), f"real texts, middle {st.median(b for b, _ in q):+.1%}, highest", "; ".join(f"{a[:24]} {b:+.1%}" for b, a in q[:6]), "|", N, "words each")


if __name__ == "__main__":
    long() if "long" in sys.argv[2:] else main()
