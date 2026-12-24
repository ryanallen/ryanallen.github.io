"""Where did the line-opening ch- and sh- words go? A count for other people's finding.

    python -X utf8 voynich/tools/line-ch.py          writes meaning/line-ch.tsv
    python -X utf8 voynich/tools/line-ch.py --self-test

René Zandbergen listed on 21 August 1998 the letters that stand before ch at the start of a line (ych, tch, pch, dch); Jorge Stolfi wrote on
23 November 1998 that words in dch- and dsh- are nearly always line-first; Emma May Smith and Marco Ponzi in 2017 (voynich.ninja thread 61)
read a line-first "ychor chor" as "chor chor" with a letter put on. tavie counted in 2024 (thread 4343) how many ch- words are missing from
line starts. Counted here, on lines after a paragraph's first, three words or more: how many lines open with c (EVA ch, sh and the like), how
many would if line openers were like the words inside lines, and the same for a word that has one letter and then c.
"""
import collections, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
ROOT = pathlib.Path(__file__).resolve().parents[1]


def count(L):
    """L: lines as lists of words. Returns lines, opens with c, expected, opens with x then c, expected, the letters in front."""
    ins = [w for l in L for w in l[1:]]
    c = lambda w: w[0] == "c"
    xc = lambda w: len(w) > 1 and w[1] == "c" and w[0] != "c"
    n = len(L)
    front = collections.Counter(l[0][0] for l in L if xc(l[0]))
    return n, sum(c(l[0]) for l in L), n * sum(map(c, ins)) / len(ins), sum(xc(l[0]) for l in L), n * sum(map(xc, ins)) / len(ins), front


def self_test():
    L = [["ycab", "cab", "cab", "dab"] for _ in range(50)] + [["dab", "cab", "cab", "dab"] for _ in range(50)]
    n, a, ea, b, eb, f = count(L)
    ok = (n, a, b) == (100, 0, 50) and abs(ea - 66.7) < 0.1 and eb == 0 and f["y"] == 50
    print("self-test", "pass" if ok else "FAIL", n, a, round(ea, 1), b, eb)
    return ok


def main():
    if "--self-test" in sys.argv:
        sys.exit(0 if self_test() else 1)
    import texts_all as T
    rows = []
    for copy, cname in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy")):
        for way, wname in (("A", "first way"), ("B", "second way")):
            L, first, page = [], True, None
            for l in T.copy(copy):
                if T.CUR[l["page"]] != way or not l["w"]:
                    continue
                if not (l["start"] or page != l["page"]) and len(l["w"]) >= 3:
                    L.append(l["w"])
                page = l["page"]
            n, a, ea, b, eb, f = count(L)
            rows.append([cname, wname, n, a, round(ea), round(ea) - a, b, round(eb), b - round(eb), f"{100 * (b - eb) / (ea - a):.0f}", " ".join(f"{k} {v}" for k, v in f.most_common(6))])
            print(rows[-1])
    with open(ROOT / "meaning/line-ch.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/line-ch.py\nbook\tpart\tlines\topen with ch or sh\tas many as inside words would give\tmissing\topen with a letter and then ch or sh\tas many of those as inside words would give\textra\textra as a share of the missing (%)\tthe letter in front\n")
        for x in rows:
            f.write("\t".join(map(str, x)) + "\n")


if __name__ == "__main__":
    main()
