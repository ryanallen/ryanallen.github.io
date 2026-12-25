"""Do the letters down the left edge of a paragraph spell anything?

    python -X utf8 voynich/tools/line-column.py          writes meaning/line-column.tsv
    python -X utf8 voynich/tools/line-column.py --self-test

Robert Firth asked on 23 January 1997 if a column of first letters in the Voynich is an acrostic; Michael Roe wrote on 17 July 1998 that
choosing the line-first letters looks like a separate process, "e.g. in acrostics". tavie (2024) and takrobat (2026) showed that a line's
first letter depends on the first letter of the line above. If the left edge carried words of its own, the same runs of letters would come
back down different paragraphs, more often than that letter-to-letter habit alone gives. Counted here, on paragraphs of five lines or more:
runs of 3, 4 and 5 line-first letters; how many different runs there are and what share of runs is seen twice or more; beside 200 made-up
columns from a chain that knows only which letter follows which (the first two lines of a paragraph kept apart, since paragraphs open with
their own letters).
"""
import collections, pathlib, random, statistics, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
ROOT = pathlib.Path(__file__).resolve().parents[1]


def stat(S, n):
    c = collections.Counter(tuple(s[i:i + n]) for s in S for i in range(len(s) - n + 1))
    tot = sum(c.values())
    return tot, len(c), sum(v for v in c.values() if v >= 2) / max(1, tot)


def chain(S, r):
    start = collections.Counter(s[0] for s in S)
    second, tr = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for s in S:
        second[s[0]][s[1]] += 1
        for a, b in zip(s[1:], s[2:]):
            tr[a][b] += 1
    pick = lambda c: r.choices(list(c), list(c.values()))[0]
    out = []
    for s in S:
        x = [pick(start)]
        x.append(pick(second[x[0]]))
        while len(x) < len(s):
            x.append(pick(tr[x[-1]]) if tr[x[-1]] else pick(start))
        out.append(x)
    return out


def compare(S, r, n, times=200):
    tot, dist, rep = stat(S, n)
    sim = [stat(chain(S, r), n) for _ in range(times)]
    return tot, dist, min(x[1] for x in sim), max(x[1] for x in sim), rep, statistics.mean(x[2] for x in sim), max(x[2] for x in sim)


def self_test():
    r = random.Random(1)
    words = ["dqyos", "sodqy", "yqdso", "oqsyd"]
    planted = [list(r.choice(words) + r.choice(words)) for _ in range(150)]      # a column that spells words
    loose = [[r.choice("dqyos") for _ in range(10)] for _ in range(150)]          # a column with no words
    a, b = compare(planted, r, 5, 60), compare(loose, r, 5, 60)
    ok = a[4] > a[6] and a[1] < a[2] and b[5] - 0.1 < b[4] <= b[6] + 0.02
    print("self-test", "pass" if ok else "FAIL", [round(x, 3) for x in a], [round(x, 3) for x in b])
    return ok


def main():
    if "--self-test" in sys.argv:
        sys.exit(0 if self_test() else 1)
    import texts_all as T
    r = random.Random(11)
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
                cur.append(l["w"][0][0])
            S = [p for p in paras if len(p) >= 5]
            for n in (3, 4, 5):
                tot, dist, lo, hi, rep, mean, top = compare(S, r, n)
                rows.append([cname, wname, len(S), n, tot, dist, lo, hi, f"{100 * rep:.1f}", f"{100 * mean:.1f}", f"{100 * top:.1f}"])
                print(*rows[-1])
    with open(ROOT / "meaning/line-column.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/line-column.py\nbook\tpart\tparagraphs\tletters in a run\truns\tdifferent runs\tfewest in 200 made-up columns\tmost in 200 made-up columns"
                "\truns seen twice or more (%)\tthe same in made-up columns (%)\tthe most in 200 made-up columns (%)\n")
        for x in rows:
            f.write("\t".join(map(str, x)) + "\n")


if __name__ == "__main__":
    main()
