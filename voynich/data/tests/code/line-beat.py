"""Do Voynich lines hold a steady number of syllables, as verse does? And does a list written in syllables look like the Voynich?

    python voynich/tools/line-beat.py FOLDER          FOLDER as in texts_all.py, with FOLDER/ll (Roman poems) and FOLDER/ud (Dante)

Beat. We don't know which Voynich letters are vowels, so every choice is tried: any set of the 13 commonest letters, 8,191 in all. A syllable is a
run of letters from the set. For each set, how much the count changes from line to line on a page, against the same page with its words mixed and
poured back into lines of the same lengths. Below 1 is steadier than chance. The best set is picked on half the pages and scored on the
other half, both ways round. In verse the vowels should come out by themselves. The last line of a Voynich paragraph is left out, because it is
short. Writes meaning/line-beat.tsv.

Lists. Latin words and verb tables, in order, cut into syllables: the share of words of four letters or more with a look-alike in the 15 before
them, and the same mixed up (tools/filler.py). Writes meaning/syllable-lists.tsv.
"""
import collections, concurrent.futures as cf, html, importlib, pathlib, random, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT, TOP, MIXES = T.grid.ROOT, 13, 12
LC = importlib.import_module("line-code")


def table(lines, ids):
    """Lines by (letter before, letter): how often each pair comes. 0 is a word's edge, TOP + 1 any rarer letter."""
    X = np.zeros((len(lines), (TOP + 2) ** 2), np.float32)
    for i, l in enumerate(lines):
        for w in l:
            a = 0
            for c in w:
                b = ids.get(c, TOP + 1)
                X[i, a * (TOP + 2) + b] += 1
                a = b
    return X


def pour(ws, sizes):
    out, at = [], 0
    for i, n in enumerate(sizes):
        l, k = [], 0
        while at < len(ws) and (not l or k + len(ws[at]) / 2 <= n):
            l.append(ws[at])
            k += len(ws[at])
            at += 1
        out.append(l)
    return out


def spread(P, W, ids, G):
    """Within-page variance of the count, for every set at once."""
    s, n = np.zeros(G.shape[1]), 0
    for p in P:
        Y = table(p, ids) @ G
        s += ((Y - Y.mean(0)) ** 2).sum(0)
        n += len(p) - 1
    return s / n


def one(job):
    name, P = job
    P = [[l for l in p if l] for p in P]
    P = [p for p in P if len(p) >= 5][:220]
    ids = {c: i + 1 for i, (c, _) in enumerate(collections.Counter(c for p in P for l in p for w in l for c in w).most_common(TOP))}
    sets = np.array([[0] + [(s >> i) & 1 for i in range(TOP)] + [0] for s in range(1, 2 ** TOP)], np.float32).T
    G = np.array([(1 - sets[a]) * sets[b] for a in range(TOP + 2) for b in range(TOP + 2)], np.float32)
    r, R = random.Random(4), []
    for half in (P[::2], P[1::2]):
        real, luck = spread(half, None, ids, G), 0
        for _ in range(MIXES):
            mixed = []
            for p in half:
                ws = [w for l in p for w in l]
                r.shuffle(ws)
                mixed.append(pour(ws, [sum(map(len, l)) for l in p]))
            luck = luck + spread(mixed, None, ids, G) / MIXES
        R.append(np.sqrt(real / luck))
    best = [int(np.argmin(x)) for x in R]
    names = list(ids)
    say = lambda b: "".join(sorted(c for i, c in enumerate(names) if (b + 1) >> i & 1))
    return name, sum(map(len, P)), (R[1][best[0]] + R[0][best[1]]) / 2, say(best[0]), say(best[1]), float(np.median(np.concatenate(R)))


def roman(folder):
    for f in sorted((folder / "ll").glob("*.html")):
        if re.search("vergil_aen1|lucretius1|ovid.met1|manilius1|juvenal", f.stem):
            t = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"(?i)<br\s*/?>|</p>", "\n", re.sub(r"(?s)<(script|style|title).*?</\1>", "", f.read_text(encoding="utf-8", errors="replace")))))
            L = [re.findall(r"[a-z]+", re.sub(r"\d+", "", l).lower()) for l in t.splitlines()]
            L = [l for l in L if 4 <= len(l) <= 10]
            yield f"Roman poem, {f.stem.split('_')[-1]}", [L[i:i + 23] for i in range(0, len(L), 23)]


def dante(folder):
    V = collections.defaultdict(list)
    for f in sorted((folder / "ud").glob("UD_Italian-Old*.conllu")):
        for l in f.read_text(encoding="utf-8").splitlines():
            if l.startswith("# sent_id"):
                work = l.split("=")[1].strip().rsplit("-", 1)[0]
            c, m = l.split("\t"), re.search(r"Canto=(\d+).*Verso=(\d+)", l)
            if m and c[0].isdigit() and T.norm(c[1]):
                n = re.search(r"-(\d+)_(\d+)", c[-1])
                V[work, int(m[1]), int(m[2])].append((int(n[1]), int(n[2]), T.norm(c[1])))
    L = [[w for _, _, w in sorted(V[k])] for k in sorted(V)]
    return [L[i:i + 23] for i in range(0, len(L), 23)]


def lists(folder):
    import filler
    B = T.bible(folder)
    la = [w for p in B["Bible, Latin"] for l in p for w in l if w.isascii()]
    syl = lambda w: re.findall(r"[^aeiouy]*[aeiouy]+(?:[^aeiouy]+$|[^aeiouy](?=[^aeiouy]))?", w) or [w]
    cut = lambda ws: [s for w in ws for s in syl(w)]
    abc, verbs = sorted(set(la)), [s + e for s in "am laud port voc cant or cur don mut par plant rog serv spect labor nunti ambul aedific pugn iudic".split() for p in
        (("o", "as", "at", "amus", "atis", "ant"), ("abam", "abas", "abat", "abamus", "abatis", "abant"), ("abo", "abis", "abit", "abimus", "abitis", "abunt"), ("em", "es", "et", "emus", "etis", "ent")) for e in p]
    by_end = sorted(set(la), key=lambda w: w[::-1])
    rows = [("Voynich", [w for l in T.copy("ZL") for w in l["w"]]), ("Voynich, second typed copy", [w for l in T.copy("IT") for w in l["w"]])]
    for n, ws in (("Latin text", la), ("Latin words in ABC order", abc), ("Latin words sorted by how they end", by_end), ("Latin verb tables", verbs)):
        rows += [(n, ws), (n + ", cut into syllables", cut(ws))]
    with open(ROOT / "meaning/syllable-lists.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/line-beat.py\ntext\tlong_words\tnear_look_alike\tmixed_up\n")
        for n, ws in rows:
            long = [w for w in ws if len(w) > 3][:20000]
            if len(long) < 150:
                continue
            res = filler.copies([[ws]])
            q = "\t".join([n, str(len(long))] + [f"{100 * v:.1f}" for v in res])
            f.write(q + "\n")
            print(q)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    folder = pathlib.Path(sys.argv[1])
    lists(folder)
    jobs = list(roman(folder)) + [("Dante", dante(folder))]
    for n, P in T.rem(folder).items():
        jobs.append((("German poem, " if n[0] == "V" else "German, not a poem, ") + n[2:], P))
    la = [w for p in T.bible(folder)["Bible, Latin"] for l in p for w in l]
    for way, say in (("B", "second way"), ("A", "first way")):
        for c, title in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy")):
            P = [[[LC.voynich(w) for w in l] for l in p] for p in T.pages([l for l in T.copy(c) if T.CUR[l["page"]] == way and not l["end"]])]
            jobs.append((f"{title}, {say}", P))
            if c == "ZL":
                jobs.append((f"Latin Bible in the Voynich's lines, {say}", LC.lay(la, P)))
    with cf.ProcessPoolExecutor(6) as ex:
        R = sorted(ex.map(one, jobs), key=lambda t: t[2])
    with open(ROOT / "meaning/line-beat.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/line-beat.py\ntext\tlines\tsteady\tletters_1\tletters_2\tusual_set\n")
        for n, k, s, a, b, m in R:
            f.write(f"{n}\t{k}\t{s:.3f}\t{a}\t{b}\t{m:.3f}\n")
    V = [t for t in R if t[0].startswith("German poem")]
    N = [t for t in R if t[0].startswith("German, not")]
    for t in R:
        if not t[0].startswith("German"):
            print(*t[:2], *(x if isinstance(x, str) else f"{x:.3f}" for x in t[2:]), sep=" | ")
    for n, v in (("German poems", V), ("German, not poems", N)):
        s = [t[2] for t in v]
        print(n, len(v), "steadiest", f"{s[0]:.3f}", v[0][3], v[0][4], "middle", f"{s[len(s) // 2]:.3f}", "least", f"{s[-1]:.3f}")


if __name__ == "__main__":
    main()
