"""Look a word up in Gerhard Köbler's dictionaries of older German, kept in sources/koebler (his copyright, not republished).

    python -X utf8 voynich/tools/old-german.py vinen pulfer unzifer        entries whose headword or listed spelling is the word
    python -X utf8 voynich/tools/old-german.py --near 2 putrifer           headwords at most 2 letters off, with their meaning
    python -X utf8 voynich/tools/old-german.py --self-test

mhd is Middle High German (the south, about 1050 to 1350 and later), mnd is Middle Low German (the north). Long marks are ignored, v and f
and u are kept apart as written, b and p count as one letter and so do d and t when --near is used, as southern scribes swapped them.
The pages are downloaded from https://www.koeblergerhard.de/mhd/mhd_a.html to mhd_z.html, and the same for mnd.
"""
import functools, html, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PLAIN = str.maketrans("āēīōūæœâêîôûäöü", "aeiouaoaeiouaou")
HEAD = r"((?:[a-zāēīōūæœâêîôûöüäß\-]+ ?\*?(?: \(\d+\))? ?, )*[a-zāēīōūæœâêîôûöüäß\-]+ ?\*?(?: \(\d+\))?) ?, %s\., "


def plain(w):
    return re.sub(r"\*| ?\(\d+\)|-| ", "", w).translate(PLAIN)


@functools.lru_cache(None)
def entries(lang):
    """Every entry of one dictionary: (its headwords and listed spellings, the text of the entry cut to 400 letters)."""
    out = []
    for f in sorted((ROOT / "sources/koebler" / lang).glob(f"{lang}_*.html")):
        b = f.read_bytes()
        try:
            t = b.decode("utf-8")
        except UnicodeDecodeError:
            t = b.decode("cp1252")
        t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
        for m in re.finditer(r"(?<= )" + HEAD % lang, t):
            out.append(([plain(h.strip()) for h in m.group(1).split(",")], t[m.start():m.start() + 400]))
    return out


def loose(w):
    return plain(w).replace("ph", "pf").replace("b", "p").replace("d", "t")


def distance(a, b):
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q = [i]
        for j, y in enumerate(b, 1):
            q.append(min(p[j] + 1, q[-1] + 1, p[j - 1] + (x != y)))
        p = q
    return p[-1]


def look(word, near=0):
    rows = []
    for lang in ("mhd", "mnd"):
        for heads, text in entries(lang):
            if near:
                d = min(distance(loose(h), loose(word)) for h in heads)
                if d <= near:
                    rows.append((d, lang, text[:170]))
            elif plain(word) in heads:
                rows.append((0, lang, text))
    return sorted(rows)


def self_test():
    bad = 0
    for word, lang, has in (("vinen", "mhd", "fīnen"), ("unzifer", "mhd", "Ungeziefer"), ("pulfer", "mhd", "Pulver"), ("leber", "mhd", "Leber"),
                            ("bocks", "mhd", "potz"), ("milch", "mhd", "Milch"), ("geiz", "mhd", "Ziege")):
        got = [t for _, l, t in look(word) if l == lang]
        if not any(has in t for t in got):
            bad += 1
            print("FAIL", word, lang, "has no entry with", has)
    if look("umen"):
        bad += 1
        print("FAIL umen should not be a headword")
    if not any("pulfer" in t for _, _, t in look("putrifer", 3)):
        bad += 1
        print("FAIL pulfer is not within 3 of putrifer")
    print("old-german self-test:", "passed" if not bad else f"{bad} to fix")
    return bad


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = sys.argv[1:]
    if "--self-test" in a:
        sys.exit(1 if self_test() else 0)
    near = 0
    if "--near" in a:
        i = a.index("--near")
        near = int(a[i + 1])
        del a[i:i + 2]
    for word in a:
        rows = look(word, near)
        print(f"{word}: {len(rows)} " + ("near" if near else "entries"))
        for d, lang, text in rows[:40]:
            print(f"  [{lang}]" + (f" {d} off" if near else ""), text)


if __name__ == "__main__":
    main()
