"""If each Voynich word were a syllable of old German verse, would the lines work the way the Voynich's do?

    python -X utf8 voynich/tools/verse-syllables.py FOLDER          FOLDER as in texts_all.py

The owner, 24 December 2026: the Voynich's lines start over like old German poems and Tibetan verse; can old German poetry help read Voynichese
itself? Two numbers set the Voynich apart from German verse written in words: the link between the end of one word and the start of the next
inside a line is about 0.15 (German poems 0.03 to 0.08, Tibetan verse in syllables 0.18), and 8% of it is left across a line break. Here every
German text with real lines is cut into syllables and each syllable is taken as a word, the lines kept. A syllable is the consonants before a
vowel group, the vowels, and the consonants after them up to the last one before the next vowel (a single consonant between vowels starts the
next syllable). Counted the way tools/evidence.py line_texts does: the same link, inside a line and across the break. Also the letters to a
unit and how many different units make up half the text. Writes meaning/verse-syllables.tsv.
"""
import collections, importlib, pathlib, random, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
T = importlib.import_module("texts_all")
J = importlib.import_module("joins")
ROOT = pathlib.Path(__file__).resolve().parents[1]
V = "aeiouyäöüâêîôûæœ"
SYL = re.compile(rf"[^{V}]*[{V}]+(?:[^{V}]+(?=[^{V}])|[^{V}]+$)?")


def syllables(w):
    s = SYL.findall(w)
    if not s:
        return [w]
    rest = w[sum(map(len, s)):]
    if rest:
        s[-1] += rest
    return s


def measure(P, r):
    I = [(a[-1], b[0]) for p in P for l in p for a, b in zip(l, l[1:])]
    X = [(a[-1][-1], b[0][0]) for p in P for a, b in zip(p, p[1:]) if a and b]
    k = min(len(I), len(X))
    if k < 100:
        return None
    i, x = st.mean(J.tie(r.sample(I, k), r) for _ in range(5)), J.tie(X, r)
    units = [w for p in P for l in p for w in l]
    c = collections.Counter(units).most_common()
    half, n = 0, 0
    for _, v in c:
        n += v
        half += 1
        if n >= len(units) / 2:
            break
    return len(X), i, x, st.mean(map(len, units)), half, st.mean(len(l) for p in P for l in p)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    books = [("Voynich", "Voynich", "as written", T.pages(T.copy("ZL"))), ("Voynich, second typed copy", "Voynich", "as written", T.pages(T.copy("IT")))]
    verse = importlib.import_module("more-texts").tibetan()[1]
    books.append(("Tibetan verse, five books", "old Tibetan verse", "syllables, as written", verse))
    for k, p in T.rem(sys.argv[1]).items():
        kind = "medieval German poem" if k[0] == "V" else "medieval German, not a poem"
        books.append((k[2:], kind, "words", p))
        books.append((k[2:], kind, "cut into syllables", [[[s for w in l for s in syllables(w)] for l in page] for page in p]))
    rows = [("text", "kind", "what counts as a word", "line breaks", "link inside a line", "link across the line break", "how much is left (%)", "letters to a word",
             "different words that make up half the text", "words to a line")]
    for name, kind, unit, P in books:
        m = measure(P, random.Random(8))
        if not m:
            continue
        n, i, x, ln, half, per = m
        rows.append((name, kind, unit, n, f"{i:.3f}", f"{x:.3f}", round(100 * x / i) if i > .02 else "", f"{ln:.1f}", half, f"{per:.1f}"))
        print(*rows[-1], sep=" | ", flush=True)
    (ROOT / "meaning/verse-syllables.tsv").write_text("# written by tools/verse-syllables.py\n" + "\n".join("\t".join(map(str, q)) for q in rows) + "\n", encoding="utf-8", newline="\n")
    print("verse-syllables", len(rows) - 1, "rows")


if __name__ == "__main__":
    main()
