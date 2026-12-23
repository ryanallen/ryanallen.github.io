"""Where in the German-speaking lands were words spelled the way the Voynich's German notes spell them?

    python voynich/tools/note-dialect.py [--all]     --all prints every spelling of each word by region

Texts: ReF, the Reference Corpus of Early New High German (zenodo.org/records/5793616, CC BY 4.0, unpacked in sources/corpora/ref), books and
manuscripts from 1350 to 1650 with their region, most words tied to a dictionary word. Only texts dated before 1550 are used. For each word
in the notes this counts the texts of a region that write it at all, and those that write it the note's way at least once. The corpus has no
Low German, so it can't speak for the north. The last row is for the reading *pox leber*, goat's liver: texts that write p in more than a
third of the words whose dictionary form starts with b. Writes anchors/note-dialect.tsv.
"""
import collections, pathlib, re, sys, unicodedata
ROOT = pathlib.Path(__file__).resolve().parent.parent
REF = ROOT / "sources/corpora/ref/ReF-v1.0.2"
REGIONS = {"westoberdeutsch": "southwest", "ostoberdeutsch": "southeast", "ostfränkisch": "Franconia", "westmitteldeutsch": "west middle", "ostmitteldeutsch": "east middle", "böhmisch-mährisch": "Bohemia"}
# note's word: dictionary word, part of speech, the note's spelling
WORDS = {"rot (f4r)": ("rot", "ADJ", r"rot"), "valsch (f116v)": ("falsch", "", r"valsch"), "so (f116v)": ("so", "", r"so"), "nim (f116v)": ("nehmen", "VVIMP", r"nim"),
         "mich (f116v)": ("ich", "", r"mich"), "leber (f116v)": ("leber", "", r"leber"), "pox for bocks (f116v)": ("bock", "", r"po(x|ck?s|chs)"),
         "gas for geiß (f116v)": ("geiß|geisz|geis", "", r"ga(s|ß|sz|z|iß)"), "mus (f66r)": ("mus", "", r"m[uv]s"), "mel (f66r)": ("mehl", "", r"mel"), "augst (f72v3)": ("august", "", r"augst")}


def plain(w):
    w = unicodedata.normalize("NFD", w.lower().replace("ſ", "s"))
    return "".join(c for c in w if unicodedata.category(c)[0] == "L")


def main():
    use = {k: collections.defaultdict(lambda: [set(), set()]) for k in WORDS}
    forms = {k: collections.defaultdict(collections.Counter) for k in WORDS}
    texts = collections.Counter()
    pb = collections.defaultdict(list)
    for f in sorted(REF.glob("ref-mlu/*.xml")) + sorted(REF.glob("ref-rub/*.xml")):
        t = f.read_text(encoding="utf-8")
        head = t[:6000]
        time, reg = re.search(r"^time: (\d+)(?:,(\d))?", head, re.M), re.search(r"^language-region: (\S+)", head, re.M)
        if not time or not reg or reg[1] not in REGIONS or int(time[1]) > 16 or (int(time[1]) == 16 and time[2] != "1"):
            continue
        reg = REGIONS[reg[1]]
        texts[reg] += 1
        b = [plain(x)[:1] for x in re.findall(r'utf="([^"]*)"[^>]*>\s*<lemma tag="b(?!e|abst)[^"]*"', t)]
        if len(b) >= 30:
            pb[reg].append(b.count("p") / len(b))
        for m in re.finditer(r'(?s)<tok_anno [^>]*utf="([^"]*)"[^>]*>(.*?)</tok_anno>', t):
            lem, pos = re.search(r'<lemma tag="([^"]*)"', m[2]), re.search(r'<pos tag="([^"]*)"', m[2])
            if not lem:
                continue
            for k, (want, p, spell) in WORDS.items():
                if re.fullmatch(want, lem[1].lower()) and (not p or pos and pos[1].startswith(p)):
                    w = plain(m[1])
                    if k.startswith("mich") and not w.startswith("m") or k.startswith("mich") and w.startswith("mi") and w.endswith("r"):
                        continue
                    if k.startswith("rot") and not re.fullmatch(r"r\w{1,3}", w):
                        continue
                    if k.startswith("pox") and not re.search(r"(s|x)$", w):
                        continue
                    forms[k][reg][w] += 1
                    use[k][reg][0].add(f.stem)
                    if re.fullmatch(spell, w):
                        use[k][reg][1].add(f.stem)
    R = [r for r in REGIONS.values() if texts[r]]
    print("texts:", dict(texts))
    rows = ["# written by tools/note-dialect.py: texts that write the word the note's way / texts that write the word\n" + "\t".join(["word"] + R)]
    for k in WORDS:
        rows.append("\t".join([k] + [f"{len(use[k][r][1])}/{len(use[k][r][0])}" for r in R]))
        print(k.ljust(24), *(f"{r}: {len(use[k][r][1])}/{len(use[k][r][0])}".ljust(20) for r in R))
        if "--all" in sys.argv:
            for r in R:
                print("     ", r, dict(forms[k][r].most_common(9)))
    rows.append("\t".join(["p for b"] + [f"{sum(x > 1 / 3 for x in pb[r])}/{len(pb[r])}" for r in R]))
    print("p for b, over a third".ljust(24), *(f"{r}: {sum(x > 1 / 3 for x in pb[r])}/{len(pb[r])}".ljust(20) for r in R))
    (ROOT / "anchors/note-dialect.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
