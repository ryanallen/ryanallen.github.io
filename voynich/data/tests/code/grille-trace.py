"""Does a table and a card with holes leave a trace? (Jorge Stolfi on the old mailing list, 21 July 2004.)

    python voynich/tools/grille-trace.py

If the words were made by sliding a card over a table of word starts, middles and ends, the same run of starts comes back each time the card
passes over the table again, so runs of starts repeat at one fixed distance. For every run of four words whose starts (the first two signs)
come back in the same order within 5,000 words, the distance between the two is counted. The count at the commonest distance (ten words or
more apart) is given beside the same count with each page's words in random order, 30 times. The same for word ends (the last two signs).
A text made here with a table of 36 by 40 starts, read over and over with three words in ten swapped for random ones, shows what a trace looks
like. Writes meaning/grille-trace.tsv.
"""
import collections, importlib, pathlib, random, statistics, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
SC = importlib.import_module("parts-sort-scribes")
T = SC.T
ROOT = pathlib.Path(__file__).resolve().parents[1]


def peak(parts, far=5000, run=4, near=10):
    at = collections.defaultdict(list)
    for i in range(len(parts) - run + 1):
        at[tuple(parts[i:i + run])].append(i)
    gap = collections.Counter()
    for ps in at.values():
        for a in range(len(ps)):
            for b in range(a + 1, len(ps)):
                d = ps[b] - ps[a]
                if d > far:
                    break
                if d >= near:
                    gap[d] += 1
    if not gap:
        return 0, 0, 0
    d, n = gap.most_common(1)[0]
    return n, d, sum(gap.values())


def measure(pages, cut, r):
    real = peak([cut(w) for page in pages for l in page for w in l])
    mixed = []
    for _ in range(30):
        s = []
        for page in pages:
            ws = [cut(w) for l in page for w in l]
            r.shuffle(ws)
            s += ws
        mixed.append(peak(s)[0])
    m, sd = statistics.mean(mixed), statistics.pstdev(mixed)
    return real, m, max(mixed), (real[0] - m) / sd if sd else 0.0


def grille(pages, r):
    """The same pages with words read off a table of 36 by 40 starts, over and over, three words in ten swapped for a random word."""
    words = [w for page in pages for l in page for w in l]
    table = [r.choice(words) for _ in range(36 * 40)]
    out, i = [], 0
    for page in pages:
        P = []
        for l in page:
            P.append([r.choice(words) if r.random() < .3 else table[(i + k) % len(table)] for k in range(len(l))])
            i += len(l)
        out.append(P)
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    r = random.Random(4)
    books = []
    for c, name in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy")):
        g = SC.voynich(c)
        for way, label in (("A", "first way"), ("B", "second way")):
            books.append((name, label, [g[p] for p in g if p in T.DEV and T.CUR[p] == way]))
    for name, label, P in books[:2]:
        books.append(("a table-and-card text made here", label, grille(P, r)))
    for i in (1, 2):
        for f, n in ((ROOT / f"sources/controls/quimqu-skribe/repo/scribe/manuscript_out/scribe_seed{i}.txt", f"quimqu's fake {i}"), (ROOT / f"sources/controls/hidden/hid2/my fake {i}.txt", f"my fake {i}")):
            g = SC.named(f)
            books.append((n, "second way", [g[p] for p in g if p in T.DEV and T.CUR[p] == "B"]))
    rows = [("book", "pages", "part of the word", "runs that come back", "most at one distance", "that distance, in words", "the same with each page's words in random order", "the most in 30 tries", "how many spreads above")]
    for name, way, P in books:
        for part, cut in (("start", lambda w: w[:2]), ("end", lambda w: w[-2:])):
            (n, d, total), m, mx, z = measure(P, cut, r)
            rows.append((name, way, part, total, n, d, f"{m:.1f}", mx, f"{z:.1f}"))
            print(*rows[-1], sep="\t", flush=True)
    (ROOT / "meaning/grille-trace.tsv").write_text("# written by tools/grille-trace.py\n" + "\n".join("\t".join(map(str, q)) for q in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
