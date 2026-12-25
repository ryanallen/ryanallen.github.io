"""Does any one Voynich sign act like "the letter before, again"?

    python -X utf8 voynich/tools/doubling-sign.py          writes meaning/doubling-sign.tsv

Lorio Lorio's cipher of 1597 (Vienna, OeNB Cod. Ser. n. 1758, f. 3v) writes a doubled letter once and then a sign that means the same again.
Here five real Bibles are written that way (the sign is =), and every sign of the Voynich's working pages is measured beside it:
how often it stands first in a word, how often it follows itself, how often it stands second (a doubled first letter), how often it ends a word,
and how many different letters it follows (as 2 to the entropy). By its nature the sign never starts a word and never follows itself.
Pass mark, set before the Voynich was looked at: starts a word under 2% of the time, follows itself under 2%, and ends a word no more
often than the highest of the five Bibles plus 10 points. ch, sh and the benched gallows are one sign each.
"""
import collections, math, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
ROOT = pathlib.Path(__file__).resolve().parents[1]
BIBLES = ROOT / "sources/corpora/bible/x/bible-corpus-master/bibles"


def signs(w):
    w = re.sub(r"c([tkpf])h", lambda m: m[1].upper(), re.sub(r"@\d+;?|[^a-z@]", "", w))
    return w.replace("ch", "C").replace("sh", "S")


def measure(words, s):
    n = first = twin = second = last = 0
    before = collections.Counter()
    for w in words:
        for i, c in enumerate(w):
            if c == s:
                n += 1
                first += i == 0
                second += i == 1
                last += i == len(w) - 1
                if i:
                    before[w[i - 1]] += 1
                    twin += w[i - 1] == s
    t = sum(before.values())
    kinds = 2 ** -sum(v / t * math.log2(v / t) for v in before.values()) if t else 0
    return [n, 100 * n / sum(map(len, words)), 100 * first / n, 100 * twin / n, 100 * second / n, 100 * last / n, kinds]


def main():
    import texts_all as T
    rows = []
    for b in ("Italian", "Latin", "German", "Finnish", "English"):
        t = re.sub(r"<[^>]+>", " ", (BIBLES / f"{b}.xml").read_text(encoding="utf-8", errors="replace")).lower()
        w = [re.sub(r"([^\W\d_])\1", r"\1=", x) for x in re.findall(r"[^\W\d_]+", t)][:200000]
        rows.append([f"{b} Bible", "the doubling sign", *measure(w, "="), "yes"])
    top = max(r[7] for r in rows) + 10
    for way, name in (("A", "Voynich, first way"), ("B", "Voynich, second way")):
        w = [x for l in T.copy("ZL") if T.CUR[l["page"]] == way for x in map(signs, l["w"]) if x]
        for s, k in collections.Counter("".join(w)).most_common():
            if k >= 100:
                m = measure(w, s)
                rows.append([name, {"C": "ch", "S": "sh"}.get(s, f"c{s.lower()}h" if s.isupper() else s), *m, "yes" if m[2] < 2 and m[3] < 2 and m[5] <= top else "no"])
    out = ROOT / "meaning/doubling-sign.tsv"
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("# written by tools/doubling-sign.py\ntext\tsign\ttimes\tshare of all signs (%)\tstarts a word (%)\tfollows itself (%)\tstands second (%)\tends a word (%)\tkinds of letter before it\tacts like a doubling sign\n")
        for r in rows:
            r = [f"{x:.1f}" if isinstance(x, float) else str(x) for x in r]
            f.write("\t".join(r) + "\n"); print(*r, sep=" | ")


if __name__ == "__main__":
    main()
