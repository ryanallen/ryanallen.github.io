"""Neighboring short paragraphs on a star page start alike more than chance (plant-abc.py). Do real recipe books and meaningless fakes do it?

    python -X utf8 voynich/tools/star-openers.py FOLDER          FOLDER as in texts_all.py; writes meaning/star-openers.tsv

Each paragraph's first word (then its second, and its third) beside the next paragraph's on its page: the same first two letters? For the
Voynich and the fakes ch and sh are one letter and a tall letter at the front comes off. Luck is the paragraphs of the text mixed up across
its pages, 2,000 times. The Voynich and quimqu's five fakes: the working star pages. The cookbooks: every one typed out with its own pages
by the University of Graz (CoReMA, as in middles.py) with 40 pairs or more, a recipe's title counting as its start.
"""
import csv, importlib, random, statistics as st, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
M = importlib.import_module("middles")
A = importlib.import_module("plant-abc")
ROOT, N = A.ROOT, 2000
A.N = N


def openers(pages, k):
    """The Kth word of the first line of each paragraph, page by page."""
    out, seen = [], set()
    for p in pages:
        q = []
        for w, para, opens in p:
            if opens and para not in seen:
                seen.add(para)
                if len(w) > k:
                    q.append(w[k])
        out.append(q)
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    r, rows = random.Random(9), []
    with open(ROOT / "pages/holdout.tsv", encoding="utf-8") as f:
        star = {q["page"] for q in csv.DictReader((l for l in f if l[0] != "#"), delimiter="\t") if q["section"] == "S" and q["set"] == "development"}
    texts = {}
    for n in ("ZL", "IT"):
        texts[f"Voynich star pages ({n})"] = [p for k, p in M.reset_pages(n).items() if k in star]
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
        texts[f"quimqu's fake {i + 1}, star pages"] = Q
    texts.update(M.cookbooks())
    for name, pages in texts.items():
        own = name.startswith("cookbook")
        f = (lambda w: w[:2]) if own else (lambda w: A.FORMS["first two letters, tall letter taken off"](A.eva(w)))
        for k in range(3):
            items = [[f(w) for w in q] for q in openers(pages, k)]
            if sum(max(0, len(q) - 1) for q in items) < 40:
                continue
            n, real, luck, p = A.chain(items, [list(range(len(items)))], r)
            rows.append((name, k + 1, n, real, f"{luck:.1f}", f"{real / luck:.2f}" if luck else "", f"{p:.4f}"))
    (ROOT / "meaning/star-openers.tsv").write_text("# written by tools/star-openers.py\ntext\tword\tpairs\tsame\tluck\ttimes_luck\tp\n" + "\n".join("\t".join(map(str, q)) for q in rows) + "\n", encoding="utf-8", newline="\n")
    for q in rows:
        if not q[0].startswith("cookbook"):
            print(*q, sep=" | ")
    for k in (1, 2, 3):
        v = sorted(float(q[5]) for q in rows if q[0].startswith("cookbook") and q[1] == k)
        s = [q for q in rows if q[0].startswith("cookbook") and q[1] == k]
        print("cookbooks word", k, len(v), "middle", st.median(v), "range", v[0], v[-1], "above 1.5:", sum(x > 1.5 for x in v), "p<.05:", sum(float(q[6]) < .05 for q in s), "share same", st.median(q[3] / q[2] for q in s))


if __name__ == "__main__":
    main()
