"""Can you tell from the words alone where a drawing cuts a line? Visible_Judge1104 on Reddit says 49% of the time, where luck gives 14.5%.

    python voynich/tools/drawing-gap.py

Every paragraph line on the development pages with exactly one drawing in it (<-> in the typed copies) and at least three words. The program sees
the words and has to pick the gap the drawing is in. It learns from other sheets what words look like on each side of a drawing: the last one and
two letters before it, the first one and two after it, the last and first letter together, and how long the two words are. Then it scores every
gap in the line and picks the highest (a conditional logit, small weights preferred). Whole sheets are kept apart, five ways.

middle: always picking the gap nearest the middle of the line, by letters. place: only how far along the line the gap is. words: only the words.
both: the two together. Two typed copies, and quimqu's five fakes, which put drawings where the book has them. Writes meaning/drawing-gap.tsv.
"""
import collections, csv, importlib, pathlib, random, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
import texts_all as T
ROOT = grid.ROOT
LC = importlib.import_module("line-code")


def sheets():
    """page: the sheet it is on, both halves together."""
    out = {}
    with open(ROOT / "pages/holdout.tsv", encoding="utf-8") as f:
        for q in csv.DictReader((l for l in f if l[0] != "#"), delimiter="\t"):
            out[q["page"]] = q.get("bifolio") or q.get("sheet") or (q["quire"] + re.sub(r"\D.*", "", q["page"][1:]))
    return out


def read(path):
    out = []
    for t in pathlib.Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        q = re.match(r"<([^.>]+)\.([^,>]+),([^>]*)>\s*(.*)", t)
        if not q or q[1] not in T.DEV or "P" not in q[3][:3]:
            continue
        parts = [[LC.voynich(w) for w in grid.words_of(grid.clean(x), False) if w] for x in q[4].split("<->")]
        parts = [x for x in parts if x]
        if len(parts) == 2 and sum(map(len, parts)) >= 3:
            out.append((q[1], parts[0] + parts[1], len(parts[0]) - 1))
    return out


def features(ws, g, what):
    a, b, n = ws[g], ws[g + 1], sum(map(len, ws))
    at = (sum(map(len, ws[:g + 1]))) / n
    f = []
    if what != "place":
        f += [f"e{a[-1]}", f"E{a[-2:]}", f"s{b[0]}", f"S{b[:2]}", f"j{a[-1]}{b[0]}", f"la{min(len(a), 8)}", f"lb{min(len(b), 8)}"]
    if what != "words":
        f += [f"p{int(at * 8)}", f"f{g == 0}", f"l{g == len(ws) - 2}"]
    return f


def fit(train, what):
    seen = collections.Counter(f for _, ws, _ in train for g in range(len(ws) - 1) for f in features(ws, g, what))
    ids = {f: i for i, (f, c) in enumerate(seen.items()) if c >= 5}
    ids = {f: i for i, f in enumerate(ids)}
    X = [np.array([[f in fs for f in ids] for fs in ([*map(set, (features(ws, g, what) for g in range(len(ws) - 1)))])], float) for _, ws, _ in train]
    w, m = np.zeros(len(ids)), np.zeros(len(ids))
    for step in range(300):
        d = -.01 * len(train) * .1 * w
        for x, (_, _, y) in zip(X, train):
            s = x @ w
            p = np.exp(s - s.max())
            d += x[y] - (p / p.sum()) @ x
        m = .9 * m + d / len(train)
        w += .5 * m
    return ids, w


def guess(ids, w, ws, what):
    s = [sum(w[ids[f]] for f in features(ws, g, what) if f in ids) for g in range(len(ws) - 1)]
    return int(np.argmax(s))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    D, sh = ROOT / "sources/voynich-nu", sheets()
    books = {"Voynich": D / "ZL3b-n.txt", "Voynich, second typed copy": D / "data/IT2a-n.txt"}
    for i in range(1, 6):
        books[f"quimqu's fake {i}"] = ROOT / f"sources/controls/quimqu-skribe/repo/scribe/manuscript_out/scribe_seed{i}.txt"
    rows = []
    for name, path in books.items():
        L = read(path)
        S = sorted({sh[p] for p, _, _ in L})
        random.Random(2).shuffle(S)
        hit = collections.Counter()
        for k in range(5):
            out = set(S[k::5])
            train, test = [l for l in L if sh[l[0]] not in out], [l for l in L if sh[l[0]] in out]
            for what in ("place", "words", "both"):
                ids, w = fit(train, what)
                hit[what] += sum(guess(ids, w, ws, what) == y for _, ws, y in test)
            for _, ws, y in test:
                n = sum(map(len, ws))
                hit["middle"] += min(range(len(ws) - 1), key=lambda g: abs(sum(map(len, ws[:g + 1])) - n / 2)) == y
        luck = np.mean([1 / (len(ws) - 1) for _, ws, _ in L])
        rows.append([name, str(len(L)), str(len(S)), f"{luck:.1%}"] + [f"{hit[k] / len(L):.1%}" for k in ("middle", "place", "words", "both")])
        print("  ".join(rows[-1]), flush=True)
    (ROOT / "meaning/drawing-gap.tsv").write_text("# written by tools/drawing-gap.py\ntext\tlines\tsheets\tluck\tmiddle\tplace\twords\tboth\n" + "\n".join("\t".join(r) for r in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
