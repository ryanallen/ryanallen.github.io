"""Neighboring star paragraphs are alike. Did the writer half-copy the last paragraph, or does the subject drift?

    python -X utf8 voynich/tools/copy-or-subject.py FOLDER          FOLDER as in texts_all.py; writes meaning/copy-or-subject.tsv

A subject brings the same words back. Copying with changes also brings back words one letter off. For every two words of four letters or more
in two neighboring paragraphs of a page: how often are they the same word, and how often one letter off (one added, dropped or changed)? Each
as many times the rate for paragraphs of pages five or more apart. "Of the same words" leaves the words alone: near misses per same word,
near and far. Star, bath and plant pages, each alone (the star pages again without page 58, which is written the first way, Currier A), of the Voynich (two typed copies), of quimqu's five fakes and of
16 books from my own fake maker (fake-web-check.mjs into sources/controls/web-fakes), and the CoReMA cookbooks as in star-openers.py with 40
neighboring pairs or more. The spread is from the text's pages drawn again with replacement, 300 times. In the Voynich ch and sh are one letter.
"""
import collections, csv, importlib, math, pathlib, random, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
SO = importlib.import_module("star-openers")
M, A, ROOT = SO.M, SO.A, SO.ROOT
FAR, DRAWS = 5, 300


def one_off(types):
    """Each word's set of words one letter off."""
    keys = collections.defaultdict(set)
    for w in types:
        for i in range(len(w)):
            keys[w[:i] + ("*",) + w[i + 1:]].add(w)
    near = {w: set() for w in types}
    for g in keys.values():
        for w in g:
            near[w] |= g - {w}
    for w in types:
        for i in range(len(w)):
            s = w[:i] + w[i + 1:]
            if s in near:
                near[w].add(s)
                near[s].add(w)
    return near


def paragraphs(pages, own):
    out = []
    for p in pages:
        g = collections.OrderedDict()
        for w, k, _ in p:
            g.setdefault(k, []).extend(x for x in (tuple(v) if own else tuple(A.eva(v)) for v in w) if len(x) >= 4)
        out.append([collections.Counter(q) for q in g.values()])
    return out


def rates(P):
    near = one_off({w for p in P for q in p for w in q})
    def count(a, b):
        return sum(a.values()) * sum(b.values()), sum(n * b[w] for w, n in a.items()), sum(n * sum(b[v] for v in near[w] if v in b) for w, n in a.items())
    N = [[count(a, b) for a, b in zip(p, p[1:])] for p in P]
    N = [tuple(map(sum, zip(*x))) if x else (0, 0, 0) for x in N]
    whole = [sum(p, collections.Counter()) for p in P]
    F = [[count(a, b) if j - i >= FAR else None for j, b in enumerate(whole)] for i, a in enumerate(whole)]
    return N, F


def ratio(N, F, ix):
    n = [sum(N[i][k] for i in ix) for k in range(3)]
    f = [0, 0, 0]
    for i in ix:
        for j in ix:
            if F[i][j]:
                for k in range(3):
                    f[k] += F[i][j][k]
    same, off = n[1] / n[0] / (f[1] / f[0]), n[2] / n[0] / (f[2] / f[0])
    return same, off, off / same


def texts():
    T = {}
    for sec, where in (("S", "star pages"), ("S", "star pages without page 58"), ("B", "bath pages"), ("H", "plant pages")):
        with open(ROOT / "pages/holdout.tsv", encoding="utf-8") as f:
            star = {q["page"] for q in csv.DictReader((l for l in f if l[0] != "#"), delimiter="\t") if q["section"] == sec and q["set"] == "development" and not ("58" in where and q["page"].startswith("f58"))}
        for n in ("ZL", "IT"):
            T[f"Voynich {where} ({n})"] = [p for k, p in M.reset_pages(n).items() if k in star]
        for i, n in enumerate(M.FAKES):
            P, S = M.B.read(n)
            k, Q = 0, []
            for name, p, s in zip(M.fake(n), P, S):
                q = []
                for l, o in zip(p, s):
                    k += bool(o)
                    q.append((l, k, o))
                if name in star:
                    Q.append(q)
            T[f"quimqu's fake {i + 1}, {where}"] = Q
        for x in sorted((ROOT / "sources/controls/web-fakes").glob("web_*.txt"), key=lambda x: int(x.stem[4:])):
            G, k = collections.OrderedDict(), 0
            for t in x.read_text(encoding="utf-8").splitlines():
                m = re.match(r"<([^.>]+)\.[^>]*>\s*(.*)", t)
                if m and m.group(1) in star:
                    k += "<%>" in m.group(2)
                    G.setdefault(m.group(1), []).append(([w for w in re.sub(r"<[^>]*>", ".", m.group(2)).split(".") if w], k, "<%>" in m.group(2)))
            T[f"my fake {int(x.stem[4:]) + 1}, {where}"] = list(G.values())
    T.update(M.cookbooks())
    return T


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    r, rows = random.Random(3), []
    for name, pages in texts().items():
        P = paragraphs(pages, name.startswith("cookbook"))
        n = sum(max(0, len(p) - 1) for p in P)
        if n < 40 or len(P) < 12:
            continue
        N, F = rates(P)
        v = ratio(N, F, range(len(P)))
        B = []
        for _ in range(DRAWS):
            try:
                B.append(ratio(N, F, r.choices(range(len(P)), k=len(P))))
            except ZeroDivisionError:
                pass
        sd = [st.stdev(math.log(b[k]) for b in B if b[k] > 0) for k in range(3)]
        rows.append((name, n, *(x for k in range(3) for x in (f"{v[k]:.2f}", f"{v[k] * math.exp(-1.96 * sd[k]):.2f} to {v[k] * math.exp(1.96 * sd[k]):.2f}"))))
        print(*rows[-1], sep=" | ", flush=True)
    (ROOT / "meaning/copy-or-subject.tsv").write_text("# written by tools/copy-or-subject.py\ntext\tpairs\tsame_word\tsame_range\tone_off\tone_off_range\tone_off_per_same\tper_same_range\n" + "\n".join("\t".join(map(str, q)) for q in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
