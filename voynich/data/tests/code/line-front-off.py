"""Is "each line starts over" only the letter put on the front of a line's first word?

    python -X utf8 voynich/tools/line-front-off.py          writes meaning/line-front-off.tsv
    python -X utf8 voynich/tools/line-front-off.py --self-test

Inside a line, the last letter of a word helps guess the first letter of the next word. Across a line break it barely does. About four line
openers in ten are never seen inside a line, and half of those are an ordinary word with a letter on the front (line-openers.py). So: take
that letter off and measure the link across the break again. If the link comes back, lines only seemed to start over because of the added
letter. Also measured: the breaks whose next line opens with a word that is seen inside lines, with nothing taken off.
The link is the shared information between the two letters, less what the same letters give in random pairs (joins.tie), in bits.
"""
import collections, importlib, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
J = importlib.import_module("joins")
ROOT = pathlib.Path(__file__).resolve().parents[1]


def measure(paras, r):
    inside = collections.Counter(w for p in paras for l in p for w in l[1:])
    within = [(a[-1], b[0]) for p in paras for l in p for a, b in zip(l, l[1:])]
    raw, off, plain, marked = [], [], [], 0
    for p in paras:
        for a, b in zip(p, p[1:]):
            w = b[0]
            m = inside[w] == 0 and len(w) > 1 and inside[w[1:]] > 0
            marked += m
            raw.append((a[-1][-1], w[0]))
            off.append((a[-1][-1], w[1] if m else w[0]))
            if inside[w] > 0:
                plain.append((a[-1][-1], w[0]))
    t = lambda Q: J.tie(Q, r)
    return len(within), t(within), len(raw), t(raw), marked, t(off), len(plain), t(plain)


def fewer(lines):
    """Different words and words written once, as written and with the front letter off every opener that is a word plus a letter."""
    inside = collections.Counter(w for l in lines for w in l[1:])
    off = [([l[0][1:]] if inside[l[0]] == 0 and len(l[0]) > 1 and inside[l[0][1:]] > 0 else [l[0]]) + list(l[1:]) for l in lines]
    a, b = collections.Counter(w for l in lines for w in l), collections.Counter(w for l in off for w in l)
    once = lambda c: sum(v == 1 for v in c.values())
    return sum(x[0] != y[0] for x, y in zip(lines, off)), len(a), len(b), once(a), once(b)


def tied(paras, r):
    """How much the added letter depends on its word: the link between the added letter and the first letter of the word behind it, on
    openers that are a word plus a letter (lines after a paragraph's first), beside the link between the first and second letters of the
    words inside lines. In bits over random pairing."""
    lines = [l for p in paras for l in p[1:] if len(l) >= 3]
    inside = collections.Counter(w for l in lines for w in l[1:])
    marked = [(l[0][0], l[0][1]) for l in lines if inside[l[0]] == 0 and len(l[0]) > 1 and inside[l[0][1:]] > 0]
    usual = [(w[0], w[1]) for l in lines for w in l[1:] if len(w) > 1]
    return len(marked), J.tie(marked, r), J.tie(usual, r)


def self_test():
    r = random.Random(2)
    pool = ["ab", "ba", "aa", "bb"]
    def line(prev_last, mark):
        ws = []
        last = prev_last
        for i in range(5):
            w = r.choice([x for x in pool if x[0] != last])     # a word never starts with the letter before it
            ws.append(w)
            last = w[-1]
        if mark:
            ws[0] = "x" + ws[0]
        return ws
    paras = []
    for _ in range(300):
        p, last = [], "a"
        for _ in range(6):
            l = line(last, True)
            p.append(l)
            last = l[-1][-1]
        paras.append(p)
    m = measure(paras, r)
    ok = m[3] < 0.02 and m[5] > 0.5 and fewer([["xab", "ab", "ba"], ["ba", "ab", "ab"]]) == (1, 3, 2, 1, 0)
    print("self-test", "pass" if ok else "FAIL", round(m[3], 3), round(m[5], 3))
    return ok


def main():
    if "--self-test" in sys.argv:
        sys.exit(0 if self_test() else 1)
    import texts_all as T
    r = random.Random(4)
    rows = []
    for copy, cname in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy")):
        for way, wname in (("A", "first way"), ("B", "second way")):
            paras, cur, page = [], None, None
            for l in T.copy(copy):
                if T.CUR[l["page"]] != way or not l["w"]:
                    continue
                if l["start"] or cur is None or page != l["page"]:
                    cur, page = [], l["page"]
                    paras.append(cur)
                cur.append(l["w"])
            m = measure([p for p in paras if len(p) >= 2], r) + fewer([l for p in paras for l in p]) + tied(paras, r)
            rows.append([cname, wname] + [f"{x:.3f}" if isinstance(x, float) else str(x) for x in m])
            print(cname, wname, rows[-1][2:])
    with open(ROOT / "meaning/line-front-off.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/line-front-off.py\nbook\tpart\tpairs of words inside a line\tlink inside a line (bits)\tline breaks\tlink across the break (bits)"
                "\topeners that are a word with a letter on the front\tlink across the break with that letter off (bits)"
                "\tbreaks where the opener is a word seen inside lines\tlink across those breaks (bits)"
                "\tline openers changed, first lines of paragraphs too\tdifferent words as written\tdifferent words with the letter off\twords written once as written\twords written once with the letter off"
                "\topeners counted for the next column\tlink between the added letter and its word's first letter (bits)\tlink between a word's first and second letters inside lines (bits)\n")
        for x in rows:
            f.write("\t".join(x) + "\n")


if __name__ == "__main__":
    main()
