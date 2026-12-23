
"""The joining rule inside and across the lines of poems and lists from outside the medieval German set, all saved in one table.

    python voynich/tools/joins-outside.py FOLDER

How much the last letter of a word says about the first letter of the next, in bits above chance, inside a line and over the line break, the same
number of pairs each way. The third measure cuts the same words every seven words instead of where the lines end. FOLDER holds ll (Roman poems,
thelatinlibrary.com), cz (Czech poems, github.com/versotym/corpusCzechVerse), syrus.html (one-line sayings, thelatinlibrary.com), crem (poems as
scribes wrote them, CREMMA, github.com/HTR-United) and ud (Universal Dependencies,
whose Old Italian set marks Dante by canto and verse). Words in crem are mixed only inside a page, so the spelling of a page
can not pass for a rule. Writes meaning/joins-outside.tsv.
"""
import collections, html, importlib, json, pathlib, random, re, statistics as st, sys, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).parent))
J, ROOT = importlib.import_module("joins"), pathlib.Path(__file__).resolve().parents[1]
F, r = pathlib.Path(sys.argv[1]), random.Random(8)
CREM = {"cremma-medieval": ("bodmer_168", "vaticane_reg", "bnf_fr_24428", "pennsylvania_codex_909"),
        "CREMMA-Medieval-LAT": ("LaurentianusPluteus33.31", "LaurentianusPluteus39.34", "Latin8236", "CCCC-MSS-236")}
plain = lambda w: "".join(c for c in unicodedata.normalize("NFD", html.unescape(w).lower()) if unicodedata.category(c)[0] == "L")
whole = lambda w: "".join(c for c in unicodedata.normalize("NFC", w).lower() if c.isalpha())
NAMES = {"columella_columella.rr10": "Columella, On Farming, book 10", "lucretius_lucretius1": "Lucretius, On the Nature of Things, book 1",
         "lucretius_lucretius6": "Lucretius, On the Nature of Things, book 6", "manilius1": "Manilius, Astronomica, book 1", "ovid_ovid.fasti1": "Ovid, Fasti, book 1",
         "ovid_ovid.met1": "Ovid, Metamorphoses, book 1", "vergil_aen1": "Virgil, Aeneid, book 1", **{f"vergil_geo{i}": f"Virgil, Georgics, book {i}" for i in range(1, 5)},
         "bodmer_168": "Bodmer Library, manuscript 168", "vaticane_reg": "Vatican Library, Reg. manuscript", "bnf_fr_24428": "National Library of France, fr. 24428",
         "pennsylvania_codex_909": "University of Pennsylvania, Codex 909", "LaurentianusPluteus33.31": "Laurentian Library, Plut. 33.31",
         "LaurentianusPluteus39.34": "Laurentian Library, Plut. 39.34", "Latin8236": "National Library of France, lat. 8236", "CCCC-MSS-236": "Corpus Christi College, Cambridge, MS 236"}
rows = []


def text(f):
    t = re.sub(r"(?s)<(script|style|title).*?</\1>", "", f.read_text(encoding="utf-8", errors="replace"))
    return html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"(?i)<br\s*/?>|</?p[^>]*>", "\n", t))).splitlines()


def tie(Q):
    """Q: [(page, last letter, first letter)]"""
    by = collections.defaultdict(list)
    for p, x, y in Q:
        by[p].append((x, y))
    z = []
    for _ in range(20):
        q = []
        for v in by.values():
            b = [y for _, y in v]
            r.shuffle(b)
            q += zip([x for x, _ in v], b)
        z.append(J.mi(q))
    return J.mi([(x, y) for _, x, y in Q]) - st.mean(z)


def add(name, kind, blocks):
    """blocks: [(page, [line: [words]])]; a line break counts only inside a block."""
    I = [(p, a[-1], b[0]) for p, q in blocks for l in q for a, b in zip(l, l[1:])]
    X = [(p, a[-1][-1], b[0][0]) for p, q in blocks for a, b in zip(q, q[1:])]
    C = []
    for p, q in blocks:
        w = [x for l in q for x in l]
        c = [w[i:i + 7] for i in range(3, len(w) - 7, 7)]
        C += [(p, a[-1][-1], b[0][0]) for a, b in zip(c, c[1:])]
    n = min(len(I), len(X), 3000)
    if n < 100:
        return print(name, "too few", n)
    mean = lambda Q: st.mean(tie(r.sample(Q, min(n, len(Q)))) for _ in range(5))
    i, x, c = mean(I), mean(X), mean(C) if len(C) >= n * .5 else None
    rows.append((NAMES.get(name, name), kind, len(X), f"{i:.3f}", f"{x:.3f}", f"{100 * x / i:.0f}", "" if c is None else f"{100 * c / i:.0f}"))
    print(*rows[-1], sep="\t", flush=True)


sys.stdout.reconfigure(encoding="utf-8")
for f in sorted((F / "ll").glob("*.html")):
    if re.search("vergil|lucretius|ovid|manilius|rr10", f.stem):
        L = [re.findall(r"[a-z]+", re.sub(r"\d+", "", l).lower()) for l in text(f)]
        add(f.stem, "Roman poem", [(0, [l for l in L if 4 <= len(l) <= 10])])
for f in sorted((F / "cz").glob("*.json")):
    P = json.loads(f.read_text(encoding="utf-8"))
    B = [(0, [l for l in ([w for w in (whole(x) for x in re.findall(r"[^\W\d_]+", v["text"])) if w] for v in s) if len(l) > 2]) for p in P for s in p["body"]]
    add(f"{P[0]['b_author']['name']}", "Czech poems", B)
L = [l for l in ([whole(w) for w in re.findall(r"[^\W\d_]+", x)] for x in text(F / "syrus.html")) if 3 <= len(l) <= 14]
add(f"Publilius Syrus, {len(L)} sayings", "list, one to a line", [(0, L)])
V = collections.defaultdict(list)
for f in sorted((F / "ud").glob("UD_Italian-Old*.conllu")):
    work = ""
    for l in f.read_text(encoding="utf-8").splitlines():
        if l.startswith("# sent_id"):
            work = l.split("=")[1].strip().rsplit("-", 1)[0]
        c, m = l.split("\t"), re.search(r"Canto=(\d+).*Verso=(\d+)", l)
        if m and c[0].isdigit() and whole(c[1]):
            q = re.search(r"-(\d+)_(\d+)", c[-1])
            V[work, int(m[1]), int(m[2])].append((int(q[1]), int(q[2]), whole(c[1])))
D = collections.defaultdict(list)
for k in sorted(V):
    D[k[:2]].append([w for _, _, w in sorted(V[k])])
add("Dante, Divine Comedy", "Italian poem", [(0, q) for q in D.values()])
for d, books in CREM.items():
    for k in books:
        B = []
        for f in sorted((F / "crem" / d).glob(k + "*.xml")):
            if "chocomufin" not in f.name and f.with_name(f.stem + ".chocomufin.xml").exists():
                continue  # the same page twice
            for block in re.findall(r"<TextBlock.*?</TextBlock>", f.read_text(encoding="utf-8", errors="replace"), re.S):
                L = []
                for tl in re.findall(r"<TextLine.*?</TextLine>", block, re.S):
                    ws = [w for w in map(plain, " ".join(re.findall(r"CONTENT=\"([^\"]*)\"", tl)).split()) if w]
                    if len(ws) > 2 and len(ws[0]) == 1:  # the first letter often stands apart
                        ws = [ws[0] + ws[1]] + ws[2:]
                    if len(ws) > 2:
                        L.append(ws)
                B.append((f.name, L))
        add(k, "French poem, as the scribe wrote it" if d == "cremma-medieval" else "Latin poem, as the scribe wrote it", B)
(ROOT / "meaning/joins-outside.tsv").write_text("# written by tools/joins-outside.py\n" + "\n".join("\t".join(map(str, q)) for q in [("text", "kind", "breaks", "inside", "across", "kept", "kept_cut_at_seven"), *rows]) + "\n", encoding="utf-8", newline="\n")

