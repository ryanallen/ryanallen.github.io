"""Which letter opens each line of a paragraph, by the line's number in the paragraph. A recount of other people's finding.

    python -X utf8 voynich/tools/line-second.py          writes meaning/line-second.tsv
    python -X utf8 voynich/tools/line-second.py --self-test

tavie showed on 7 August 2024 (voynich.ninja thread 4343) that a line's first letter depends on the line above. takrobat wrote on 30 September
and 3 October 2026 (thread 6139) that line openers step d, q, y more often than the reverse, and that the second line of a paragraph often
opens with d or o and rarely with q. Counted here on both typed copies, for paragraphs of four lines or more: the share of each opening
letter on line 1, 2, 3, 4, 5 and 6 on. And how far line 2's openers are from those of lines 3 on (half the sum of the differences in share),
beside the same with lines 2 on put in random order inside each paragraph, 300 times.
"""
import collections, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
ROOT = pathlib.Path(__file__).resolve().parents[1]
LETTERS = "ptkfdqoys"


def gap2(paras):
    a = collections.Counter(p[1][0][0] for p in paras)
    b = collections.Counter(l[0][0] for p in paras for l in p[2:])
    na, nb = sum(a.values()), sum(b.values())
    return sum(abs(a[k] / na - b[k] / nb) for k in set(a) | set(b)) / 2


def mixed(paras, r, n=300):
    out = []
    for _ in range(n):
        q = []
        for p in paras:
            rest = p[1:]
            r.shuffle(rest)
            q.append([p[0]] + rest)
        out.append(gap2(q))
    return sum(out) / n, max(out)


def self_test():
    r = random.Random(1)
    w = lambda c: [c + "x", "aa", "bb"]
    marked = [[w("p"), w("d")] + [w(r.choice("qoys")) for _ in range(4)] for _ in range(100)]
    plain = [[w("p")] + [w(r.choice("dqoys")) for _ in range(5)] for _ in range(100)]
    ok = gap2(marked) == 1 and mixed(marked, r, 50)[1] < 0.5 and gap2(plain) < 0.25
    print("self-test", "pass" if ok else "FAIL", gap2(marked), round(gap2(plain), 3))
    return ok


def main():
    if "--self-test" in sys.argv:
        sys.exit(0 if self_test() else 1)
    import texts_all as T
    r = random.Random(1)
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
            paras = [p for p in paras if len(p) >= 4]
            by = collections.defaultdict(collections.Counter)
            for p in paras:
                for i, l in enumerate(p):
                    by[min(i, 5)][l[0][0]] += 1
            g = gap2(paras)
            m, mx = mixed(paras, r)
            for i in range(6):
                n = sum(by[i].values())
                rows.append([cname, wname, str(len(paras)), "6 on" if i == 5 else str(i + 1), str(n)] + [f"{100 * by[i][c] / n:.0f}" for c in LETTERS]
                            + ([f"{g:.3f}", f"{m:.3f}", f"{mx:.3f}"] if i == 1 else ["", "", ""]))
            print(cname, wname, len(paras), "line 2 against lines 3 on", round(g, 3), "mixed", round(m, 3), "most of 300", round(mx, 3))
    with open(ROOT / "meaning/line-second.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/line-second.py\nbook\tpart\tparagraphs\tline of the paragraph\tlines\t" + "\t".join(f"opens with {c} (%)" for c in LETTERS)
                + "\tline 2 against lines 3 on\tthe same with lines 2 on mixed\tthe most in 300 mixes\n")
        for x in rows:
            f.write("\t".join(x) + "\n")


if __name__ == "__main__":
    main()
