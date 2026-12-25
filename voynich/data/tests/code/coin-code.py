"""Is a message hidden in which of two look-alike letters the writer picked, as in Francis Bacon's two-letter code?

    python voynich/tools/coin-code.py FOLDER     FOLDER as in texts_all.py

Every k or t (then ch or sh, r or l, in or iin, e or ee, p or f, two mixed runs, and k t p f as four signs) is read off in order as a run of 0s and 1s.
In such a code each group of 2 to 8 picks stands for one letter, so groups cut in the right place repeat far more than groups cut one pick later.
gap: repeated groups cut from the start of each line, paragraph, page or the whole book, less the mean of the other places to cut, over what
mixing gives (standard deviations). mixing: picks trade places inside one page, among the ones with the same sign after them and the same place on
the line, 200 times, which keeps every habit and loses a message. top_of_all: how often one of the mixed books has a gap as big anywhere among the
32 ways to cut that run. Planted: the start of a German Bible written into the real book's own picks, five picks to a letter, starting again at each
line, paragraph, page or never. all: every pick carries it. half: every other page does. my fake: 15 books my fake maker wrote, with nothing in them. Development pages only. Writes meaning/coin-code.tsv.
"""
import collections, concurrent.futures as cf, pathlib, random, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT = pathlib.Path(__file__).resolve().parents[1]
RUNS = {"k or t": (r"k|t", {"k": 0, "t": 1}), "ch or sh": (r"ch|sh", {"ch": 0, "sh": 1}), "r or l": (r"r|l", {"r": 0, "l": 1}),
        "in or iin": (r"i+n", {"in": 0, "iin": 1}), "e or ee": (r"e+", {"e": 0, "ee": 1}), "p or f": (r"p|f", {"p": 0, "f": 1}),
        "k or t, ch or sh": (r"ch|sh|k|t", {"ch": 0, "k": 0, "sh": 1, "t": 1}),
        "k or t, ch or sh, r or l": (r"ch|sh|k|t|r|l", {"ch": 0, "k": 0, "r": 0, "sh": 1, "t": 1, "l": 1}),
        "k, t, p or f": (r"k|t|p|f", {"k": 0, "t": 1, "p": 2, "f": 3})}
CUTS = ("line", "paragraph", "page", "book")
SIZE = range(2, 9)
MIX = 200


def picks(L, run):
    pat, val = RUNS[run]
    v, cls, at, para = [], [], [], 0
    for n, l in enumerate(L):
        para += bool(l["start"])
        for i, w in enumerate(l["w"]):
            place = 0 if i == 0 else 2 if i == len(l["w"]) - 1 else 1
            for m in re.finditer(pat, w):
                if m.group() in val:
                    v.append(val[m.group()])
                    cls.append((l["page"], w[m.end():m.end() + 1], place, m.group()[0] if run.count(" or ") > 1 else "", bool(l["start"])))
                    at.append((n, para, l["page"], 0))
    if run.count(" or ") > 1:
        side = {"c": "h", "s": "h", "k": "g", "t": "g", "r": "r", "l": "r"}
        cls = [(a, b, c, side[d], e) for a, b, c, d, e in cls]
    return np.array(v), cls, at


def cutter(at, base):
    """For each way to cut and each shift: the index of the first pick of every whole group."""
    out = {}
    for c, how in enumerate(CUTS):
        blocks, s = [], 0
        for i in range(1, len(at) + 1):
            if i == len(at) or at[i][c] != at[s][c]:
                blocks.append((s, i))
                s = i
        for b in SIZE:
            if base ** b > 300:
                continue
            out[how, b] = [np.concatenate([np.arange(s + k, e - b + 1, b) for s, e in blocks]) for k in range(b)]
    return out


def gaps(v, C, base):
    r = []
    for (how, b), S in C.items():
        code = sum(v[np.minimum(np.arange(len(v)) + j, len(v) - 1)] * base ** j for j in range(b))
        f = []
        for idx in S:
            n = len(idx)
            c = np.bincount(code[idx], minlength=base ** b)
            f.append((c * (c - 1)).sum() / max(1, n * (n - 1)) * base ** b)
        r.append(f[0] - np.mean(f[1:]))
    return np.array(r)


def test(job):
    name, run, v, cls, at = job
    base = 4 if run == "k, t, p or f" else 2
    C = cutter(at, base)
    G = collections.defaultdict(list)
    for i, c in enumerate(cls):
        G[c].append(i)
    G = [np.array(x) for x in G.values() if len(x) > 1]
    r, real, Z = np.random.default_rng(1), gaps(v, C, base), []
    for _ in range(MIX):
        z = v.copy()
        for x in G:
            z[x] = v[r.permutation(x)]
        Z.append(gaps(z, C, base))
    Z = np.array(Z)
    m, s = Z.mean(0), Z.std(0) + 1e-12
    x, tops = (real - m) / s, ((Z - m) / s).max(1)
    order = np.argsort(-x)
    k = list(C)[order[0]]
    five = [f"{x[i]:.1f}" for i, q in enumerate(C) if q[1] == 5]
    return name, run, len(v), k[0], k[1], float(x[order[0]]), float((1 + (tops >= x[order[0]]).sum()) / (MIX + 1)), " ".join(five)


def plant(v, at, text, c, half):
    """Bacon's own five-pick letters, i and j one letter, u and v one letter."""
    abc = "abcdefghiklmnopqrstuwxyz"
    bits = [int(x) for ch in text.replace("j", "i").replace("v", "u") if ch in abc for x in f"{abc.index(ch):05b}"]
    z, n, pages, s = v.copy(), 0, [], 0
    for i in range(1, len(at) + 1):
        if i == len(at) or at[i][c] != at[s][c]:
            if at[s][2] not in pages:
                pages.append(at[s][2])
            if not half or pages.index(at[s][2]) % 2 == 0:
                for j in range(s, s + (i - s) // 5 * 5):
                    z[j] = bits[n % len(bits)]
                    n += 1
            s = i
    return z


def fake(f):
    """One of our fakes, laid out line by line as the real book is, working pages only."""
    out = []
    for t in f.read_text(encoding="utf-8").splitlines():
        q = re.match(r"<([^.>]+)\.[^,>]+,[^>]*>\s*(.*)", t)
        if q and q.group(1) in T.DEV:
            w = [x for x in re.sub(r"<[^>]*>", "", q.group(2)).split(".") if x]
            if w:
                out.append({"page": q.group(1), "w": w, "start": "<%>" in q.group(2)})
    return out


def main():
    text = "".join(w for p in T.bible(sys.argv[1])["Bible, German"] for l in p for w in l)
    text = T.norm(text)
    jobs = []
    for c in ("ZL", "IT", "RF"):
        L = T.copy(c)
        for run in RUNS:
            v, cls, at = picks(L, run)
            jobs.append((f"Voynich {c}", run, v, cls, at))
            if c == "ZL" and run in ("k or t", "ch or sh", "p or f"):
                for i, how in enumerate(CUTS):
                    for half in (0, 1) if how != "book" else (0,):
                        jobs.append((f"planted, new at each {how}, {'half' if half else 'all'}", run, plant(v, at, text, i, half), cls, at))
    for d in ("hid2", "back-full", "first2"):
        for f in sorted((ROOT / "sources/controls/hidden" / d).glob("*.txt")):
            if "letter" not in f.stem:
                for run in RUNS:
                    jobs.append((f"my fake ({d.replace('hid2', 'plain')} {f.stem.split()[-1]})", run, *picks(fake(f), run)))
    with cf.ProcessPoolExecutor(8) as ex:
        R = list(ex.map(test, jobs))
    for x in R:
        print(x[0].ljust(36), x[1].ljust(26), x[2], f"{x[3]:10}", x[4], f"gap {x[5]:5.1f}", f"top {x[6]:.3f}", "| fives:", x[7])
    (ROOT / "meaning/coin-code.tsv").write_text("# written by tools/coin-code.py\ntext\tpicks_between\tpicks\tbiggest_gap_cut_at\tgroup_of\tgap\ttop_of_all\tgaps_for_fives_line_paragraph_page_book\n" + "\n".join("\t".join(f"{v:.3g}" if isinstance(v, float) else str(v) for v in x) for x in R) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
