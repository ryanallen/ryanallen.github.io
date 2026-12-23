"""Do the spaces in the Voynich really divide words? The labels beside the drawings are the check.

    python voynich/tools/label-words.py FOLDER       FOLDER as in texts_all.py

A label is one word standing alone, so nobody had to decide where it ends. If the spaces in the paragraphs divide words, many labels should turn
up there as whole words. Robert Firth proposed this check in January 1992 (his note 10); Marco Ponzi counted it in September 2016 and Rene
Zandbergen read the count as strong evidence for the spaces. What was missing is how many labels would turn up if the spaces were NOT word breaks.
So every line keeps its letters and its number of spaces, and only the spaces move:
    lengths     the line's own word lengths in random order
    rule 1+1    spaces put by how often one falls between those two letters in the real text (a rule such as "always after y")
    rule 2+2    the same by the two letters before and the two after
If a rule about letters is all the spaces are, the rule rows should find as many labels as the real spaces do.
For comparison, old books and Bibles: the words that come up once each in the pages after the first 25,000 words stand in for
labels. Labels: one word, 4 letters or more, each different one once. Text: paragraphs only. The 40 pages of pages/holdout.tsv stay out. ZL and Takahashi.
Writes meaning/label-words.tsv (counts) and meaning/label-words-list.tsv (every label).
"""
import collections, importlib, math, pathlib, random, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid, texts_all as T
ROOT, TRIES = grid.ROOT, 60
FILES = {"Voynich": "sources/voynich-nu/ZL3b-n.txt", "Voynich, second typed copy": "sources/voynich-nu/data/IT2a-n.txt"}


def read(path, out):
    labels, text = {}, []
    for t in path.read_text(encoding="utf-8", errors="replace").splitlines():
        q = re.match(r"<([^.>]+)\.([^,>]+),(..)([^>]*)>\s*(.*)", t)
        if not q or q[1] in out:
            continue
        w = [x for x in grid.words_of(grid.clean(q[5]), False) if x and "?" not in x and "@" not in x]
        if q[3][1] == "L" and len(w) == 1 and len(w[0]) >= 4:
            labels.setdefault(w[0], f"{q[1]}.{q[2]}")
        elif q[3][1] == "P" and len(w) > 1:
            text.append(w)
    return labels, text


def stand_in(P):
    """A book's first 25,000 words as text, and up to 500 words written once each in what follows as its labels."""
    L, n, text, late = [l for p in P for l in p], 0, [], []
    for l in L:
        (text if n < 25000 else late).append(l)
        n += len(l)
    c = collections.Counter(x for l in late[:4000] for x in l if len(x) >= 4)
    once = sorted(x for x, k in c.items() if k == 1)
    return {x: "" for x in random.Random(5).sample(once, min(500, len(once)))}, [l for l in text if len(l) > 1]


def rule(text, a, b):
    """{(letters before, letters after): how often a space falls there}"""
    c = collections.defaultdict(lambda: [0, 0])
    for w in text:
        s, cuts = "".join(w), set()
        for x in w[:-1]:
            cuts.add((max(cuts) if cuts else 0) + len(x))
        for i in range(1, len(s)):
            v = c[s[max(0, i - a):i], s[i:i + b]]
            v[0] += i in cuts
            v[1] += 1
    return {k: (v[0] + .01) / (v[1] + .02) for k, v in c.items()}


def respace(w, how, r, R):
    if how == "lengths":
        n = [len(x) for x in w]
        r.shuffle(n)
        cuts = [sum(n[:i]) for i in range(1, len(n))]
    else:
        a = b = int(how[-1])
        s = "".join(w)
        # Gumbel noise on the log odds draws len(w)-1 places without putting any back, each by its odds
        g = lambda i: math.log((p := R[s[max(0, i - a):i], s[i:i + b]]) / (1 - p)) - math.log(-math.log(r.random()))
        cuts = sorted(sorted(range(1, len(s)), key=g, reverse=True)[:len(w) - 1])
    s = "".join(w)
    return [s[i:j] for i, j in zip([0, *cuts], [*cuts, len(s)])]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    out = {l.split("\t")[0] for l in (ROOT / "pages/holdout.tsv").read_text(encoding="utf-8").splitlines() if l.split("\t")[-1].strip() == "final"}
    rows, every = [], []
    books = {n: read(ROOT / f, out) for n, f in FILES.items()}
    B = T.bible(sys.argv[1])
    books |= {n: stand_in(B[n]) for n in ("Bible, Latin", "Bible, Italian", "Bible, German", "Bible, Hebrew", "Bible, Arabic", "Bible, Turkish", "Bible, Finnish", "Bible, Vietnamese") if n in B}
    M = importlib.import_module("meaning").texts()
    books |= {n: stand_in(M[n][1]) for n in ("latin-macer", "french-menagier")}
    for name, (labels, text) in books.items():
        have = collections.Counter(x for w in text for x in w)
        found = lambda h: 100 * sum(x in h for x in labels) / len(labels)
        r = random.Random(3)
        row = [name, len(labels), sum(map(len, text)), f"{found(have):.1f}"]
        print(name, len(labels), "labels,", sum(map(len, text)), "words: real spaces", row[-1])
        for how in ("lengths", "rule 1", "rule 2"):
            R = rule(text, int(how[-1]), int(how[-1])) if how != "lengths" else None
            got, same = [], []
            for _ in range(TRIES):
                U = [respace(w, how, r, R) for w in text]
                got.append(found({x for w in U for x in w}))
                same.append(st.mean(len(set(a) & set(b)) / len(set(b)) for a, b in zip(U[:400], text)))
            row += [f"{st.mean(got):.1f}", f"{max(got):.1f}"]
            print("   ", how, "average", row[-2], "highest of", TRIES, row[-1], f"| words kept {st.mean(same):.2f}")
        rows.append(row)
        if name not in FILES:
            continue
        whole = " ".join(".".join(w) for w in text)
        run = "\n".join("".join(w) for w in text)
        for x, at in labels.items():
            every.append((name, x, at, have[x], "whole word" if have[x] else "inside a longer word" if x in whole else "across a space" if x in run else "no"))
    with open(ROOT / "meaning/label-words.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/label-words.py\ntext\tlabels\twords\treal\tlengths\tlengths_top\trule1\trule1_top\trule2\trule2_top\n" + "".join("\t".join(map(str, q)) + "\n" for q in rows))
    with open(ROOT / "meaning/label-words-list.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/label-words.py\ntext\tlabel\twhere\ttimes\tin_text\n" + "".join("\t".join(map(str, q)) + "\n" for q in every))
    for n in FILES:
        print(n, collections.Counter(q[4] for q in every if q[0] == n))


if __name__ == "__main__":
    main()
