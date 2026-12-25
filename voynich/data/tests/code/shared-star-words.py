"""Which words do neighboring star paragraphs share, more than chance? (copy-or-subject.py says whole words come back nearby.)

    python -X utf8 voynich/tools/shared-star-words.py FOLDER          FOLDER as in texts_all.py; writes meaning/shared-star-words.tsv

For each word of four letters or more in the working star pages: the pairs of same words in neighboring paragraphs of a page, against the pairs
expected from how often it comes in pages five or more apart. Words are ordered by the pairs above what is expected. And how much of the whole
excess one page or a few words carry: the nearness (1 is none) again with each page left out in turn, and with the top 5, 10 and 20 words out.
The same for my fake 5, the one fake that repeats words nearby as much as the Voynich, and for the cookbook nearest the middle of the 34 (gr1).
"""
import collections, csv, importlib, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
C = importlib.import_module("copy-or-subject")
M, ROOT = C.M, C.ROOT


def near_far(P, drop=frozenset()):
    """For each word its same-word pairs next door and far apart, and all the pairs of words in each."""
    P = [[collections.Counter({w: n for w, n in q.items() if w not in drop}) for q in p] for p in P]
    n, f, nn, ff, where = collections.Counter(), collections.Counter(), 0, 0, collections.defaultdict(collections.Counter)
    for i, p in enumerate(P):
        for a, b in zip(p, p[1:]):
            nn += sum(a.values()) * sum(b.values())
            for w in a.keys() & b.keys():
                n[w] += a[w] * b[w]
                where[w][i] += a[w] * b[w]
    whole = [sum(p, collections.Counter()) for p in P]
    for i, a in enumerate(whole):
        for b in whole[i + C.FAR:]:
            ff += sum(a.values()) * sum(b.values())
            for w in a.keys() & b.keys():
                f[w] += a[w] * b[w]
    return n, f, nn, ff, where


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    with open(ROOT / "pages/holdout.tsv", encoding="utf-8") as f:
        star = {q["page"] for q in csv.DictReader((l for l in f if l[0] != "#"), delimiter="\t") if q["section"] == "S" and q["set"] == "development"}
    T = {}
    for n in ("ZL", "IT"):
        g = [(k, p) for k, p in M.reset_pages(n).items() if k in star]
        T[f"Voynich ({n})"] = [k for k, _ in g], C.paragraphs([p for _, p in g], False)
    G, k = collections.OrderedDict(), 0
    for t in (ROOT / "sources/controls/web-fakes/web_4.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"<([^.>]+)\.[^>]*>\s*(.*)", t)
        if m and m.group(1) in star:
            k += "<%>" in m.group(2)
            G.setdefault(m.group(1), []).append(([w for w in re.sub(r"<[^>]*>", ".", m.group(2)).split(".") if w], k, 0))
    T["my fake 5"] = list(G), C.paragraphs(list(G.values()), False)
    cb = M.cookbooks()["cookbook gr1"]
    T["cookbook gr1"] = [str(i + 1) for i in range(len(cb))], C.paragraphs(cb, True)
    rows = []
    for name, (keys, P) in T.items():
        n, f, nn, ff, where = near_far(P)
        lift = lambda q: (sum(q[0].values()) / q[2]) / (sum(q[1].values()) / q[3])
        ex = {w: n[w] - f[w] * nn / ff for w in n}
        top = sorted(ex, key=lambda w: -ex[w])
        out = [(lift(near_far(P[:i] + [[]] + P[i + 1:])), keys[i]) for i in range(len(P)) if len(P[i]) > 1]
        cut = [lift(near_far(P, frozenset(top[:k]))) for k in (5, 10, 20)]
        print(f"\n{name}: nearness {lift((n, f, nn, ff)):.2f}; one page out: lowest {min(out)[0]:.2f} without {min(out)[1]}, highest {max(out)[0]:.2f}; top 5, 10, 20 words out:", " ".join(f"{x:.2f}" for x in cut))
        for w in top[:20]:
            pg = ", ".join(f"{keys[i]} {c}" for i, c in where[w].most_common(3))
            rows.append((name, "".join(w), n[w], f"{f[w] * nn / ff:.1f}", len(where[w]), pg))
            print("  ", *rows[-1][1:], sep=" | ")
        rows.append((name, "(all words; lowest with one page out; without the top 5, 10, 20)", sum(n.values()), f"{sum(f.values()) * nn / ff:.1f}", "", f"{lift((n, f, nn, ff)):.2f}; {min(out)[0]:.2f}; " + ", ".join(f"{x:.2f}" for x in cut)))
    (ROOT / "meaning/shared-star-words.tsv").write_text("# written by tools/shared-star-words.py\ntext\tword\tpairs\texpected\tpages\twhere\n" + "\n".join("\t".join(map(str, q)) for q in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
