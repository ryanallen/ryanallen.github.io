"""Is the Voynich shortened writing? Every test of tools/more-texts.py on Latin and German typed with the scribes' short forms kept.

    python voynich/tools/shortened.py FOLDER     FOLDER as in texts_all.py

Latin: CREMMA-Medieval-LAT (github.com/HTR-United/CREMMA-Medieval-LAT, cloned to sources/corpora/shortened), typed sign for sign, one file
a page, the scribe's own lines. Each mark over or after a letter counts as a sign of its own, in the place it was typed. The same text with
the marks taken off is beside it. German: CoReMA cookbooks, each word's short form (<am>) against the long one (<ex>).
Writes meaning/shortened.tsv.
"""
import collections, concurrent.futures as cf, html, importlib, pathlib, re, statistics as st, sys, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid, texts_all as T
M = importlib.import_module("more-texts")
LAT = grid.ROOT / "sources/corpora/shortened/CREMMA-Medieval-LAT/data"
COOK = grid.ROOT / "sources/corpora/corema"
ALONE = "⁊ꝑꝓꝗꝙꝯꝰꝵꝭłħẜᷓ᷑"


def signs(w, marks):
    out = ""
    for c in unicodedata.normalize("NFD", w.lower()):
        k = unicodedata.category(c)
        if k[0] == "L" and (marks or c not in ALONE) or marks and (k == "Mn" or c in ALONE):
            out += "u" if c == "v" else "i" if c == "j" else "s" if c == "ſ" else c
    return out


def latin(marks):
    out = collections.OrderedDict()
    for f in sorted(LAT.glob("*/*.xml")):
        t = f.read_text(encoding="utf-8", errors="replace")
        L = [" ".join(re.findall(r'<String[^>]*CONTENT="([^"]*)"', l)) for l in re.findall(r"(?s)<TextLine.*?</TextLine>", t)] or re.findall(r"<Unicode>([^<]*)", t)
        P = [[w for w in (signs(x, marks) for x in re.split(r"[\s.,:;¶⁋/]+", html.unescape(l))) if w] for l in L]
        P = [l for l in P if len(l) > 1]
        if P:
            out.setdefault(f.parent.name, []).append(P)
    return out


def german(short):
    out = {}
    for n in ("wo7", "wo8", "bs1", "gr1", "wo9"):
        x = (COOK / f"{n}.xml").read_text(encoding="utf-8", errors="replace")
        x = re.sub(r"(?s)<(note|del|fw|figDesc|desc)\b[^>]*?(?<!/)>.*?</\1>", "", x[x.find("<ab>"):])
        x = re.sub(r"(?s)<ex\b[^>]*>.*?</ex>" if short else r"(?s)<am\b[^>]*>.*?</am>", "", x)
        P = [[[w for w in (signs(html.unescape(v), short) for v in re.sub(r"<[^>]+>", "", l).split()) if w] for l in re.split(r"<lb\b[^>]*>", p)] for p in re.split(r"<pb\b[^>]*>", re.sub(r"\s+", " ", x))]
        out[n] = [q for q in ([l for l in p if len(l) > 1] for p in P) if q]
    return out


def main():
    A, B = latin(True), latin(False)
    big = [k for k, P in A.items() if sum(len(l) for p in P for l in p) > 7500]
    jobs = [("The Voynich", T.pages(T.copy("ZL")), True), ("The Voynich, Takahashi", T.pages(T.copy("IT")), True)]
    for n in big:
        jobs += [(f"Latin {n}, short forms", A[n], True), (f"Latin {n}, marks off", B[n], True)]
    jobs += [("Latin, all, short forms", [p for P in A.values() for p in P], True), ("Latin, all, marks off", [p for P in B.values() for p in P], True)]
    S, L = german(True), german(False)
    for n in S:
        jobs += [(f"German {n}, short forms", S[n], True), (f"German {n}, written out", L[n], True)]
    with cf.ProcessPoolExecutor(14) as ex:
        R = list(ex.map(M.one, jobs))
    f = lambda v: f"{v:.3f}" if isinstance(v, float) else str(v)
    (grid.ROOT / "meaning/shortened.tsv").write_text("# written by tools/shortened.py\n" + "\t".join(R[0]) + "\n" + "\n".join("\t".join(map(f, r.values())) for r in R) + "\n", encoding="utf-8")
    print("words, letters a word, link in a line, over the line, long near long, pairs that share lines, look-alikes (mixed), next letter guessed, front letter")
    for r in R:
        print(r["text"].ljust(38), r["words"], *(f(r[k]) for k in ("letters_a_word", "link", "over_line", "long_near_long", "pairs_share_line", "look_alike")), f"({f(r['look_alike_mixed'])})", f(r["guess_next"]), r["front_letter"].encode("unicode_escape").decode(), r["front_words"], f(r["front_link"]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
