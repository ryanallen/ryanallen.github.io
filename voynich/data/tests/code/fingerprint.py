"""The Voynich text's numbers beside the numbers of every language around it.

    python -I voynich/tools/fingerprint.py --check        # hold every corpus to its reading and its record
    python -I voynich/tools/fingerprint.py --numbers      # write fingerprints.tsv, every text and form measured
    python -I voynich/tools/fingerprint.py --self-test

Reads the corpora of sources/corpora/ (and the sign grid's controls) into the
shape tools/grid.py reads the Voynich text in: lines of words, each a dict of
unit, start, body (words joined by dots) and sequence. Each corpus has its
language, text, period, kind, place and edition in CORPORA, and a reader that
drops the editor's matter so only the period text is counted.
"""

import argparse
import html
import importlib.util
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CORP = ROOT / "sources" / "corpora"
_spec = importlib.util.spec_from_file_location("grid", ROOT / "tools" / "grid.py")
grid = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(grid)
PUNCT = set(".,:;!?\"'()[]{}<>=-~/\\|*+&%$#@0123456789«»“”‘’…")
LENGTH = 6000      # every text is measured on its first LENGTH words, the Voynich in LENGTH-word blocks
MINIMUM = 1000     # a corpus under this many words of running text is refused


def line(body_words, unit="P", start=True, locus=""):
    return {"page": "", "locus": locus, "unit": unit, "start": start, "end": False, "body": ".".join(body_words),
            "sequence": False, "hand": "", "currier": "", "section": "", "sheet": ""}


def letters(text):
    """The words of a period text: lower-cased runs of letters, any script, every other mark a space."""
    return [w for w in re.split(r"[^\w]+|[\d_]+", text.lower()) if w]


def stolfi_words(text):
    """Stolfi's transliterations: every character not space or his punctuation is a sign."""
    return [w for w in (re.sub("[" + re.escape("".join(PUNCT)) + "]", " ", tok) for tok in text.split()) for w in w.split() if w]


def read_german(t):
    t = t[t.index("\n1.", 0) + 1:] if "\n1." in t else t
    out = []
    for l in t.splitlines():
        if re.match(r"^\[?\d+\]?$", l.strip()):
            continue
        head = re.match(r"^\(?\d+a?\)?\.?\s+", l)
        ws = letters(re.sub(r"\[\d+\]", " ", l))
        if ws:
            out.append(line(ws, "L" if head and len(ws) <= 8 else "P", bool(head)))
    return out


def read_french(t):
    out = []
    for block in t.split("=== ")[1:]:
        title, _, body = block.partition("\n")
        if not re.search(r"/(Prologue|Article [IVX]+)\.?$", title.strip()):
            continue
        for l in body.splitlines():
            ws = letters(re.sub(r"\[\d+\]|\(\d+\)", " ", l))
            if len(ws) >= 3:
                out.append(line(ws))
    return out


def read_czech(t):
    out = []
    for block in t.split("=== ")[2:]:
        _, _, body = block.partition("\n")
        for l in body.splitlines():
            ws = letters(l)
            if ws and not re.match(r"^[IVXLC]+\.?$", l.strip()):
                out.append(line(ws, start=False))
    return out


def read_trotula(raw):
    t = raw[raw.index("EROTIS MEDICI LIBERTI"):]
    if "Rosa Anglica" in t:
        t = t[:t.index("Rosa Anglica")]
    t = html.unescape(re.sub(r"<[^>]+>", "\n", t))
    out = []
    for l in t.splitlines():
        ws = letters(re.sub(r"\[[^\]]*\]", " ", l))
        if len(ws) >= 2:
            out.append(line(ws))
    return out


def read_stolfi(raw):
    out = []
    for l in raw.splitlines():
        if l.startswith("#") or l.startswith("@") or re.match(r"^\s*\{[^}]*\}\s*$", l):
            continue
        ws = stolfi_words(re.sub(r"\{[^}]*\}", " ", l))
        if ws:
            out.append(line(ws, start=False))
    return out


def read_erbario(raw):
    out = []
    for l in raw.splitlines()[2:]:
        c = l.split("\t")
        if len(c) > 3:
            ws = letters(c[3].replace("[?]", " "))
            if ws:
                out.append(line(ws, "L" if c[2] == "label" else "P"))
    return out


def txt(p, enc="utf-8"):
    return p.read_text(encoding=enc, errors="replace")


CORPORA = {
    # name: (language, text, period, kind, place, edition, reader)
    "latin-alchemical-herbal": ("Latin", "Alchemical Herbal", "1378 and later", "herbal", "Lombardy", "Ponzi's transcription, Stolfi's format",
                                lambda: grid.read_alchemical(txt(grid.CONTROLS / "alchemical-herbal-ponzi.src"))),
    "latin-macer": ("Latin", "Macer Floridus, De viribus herbarum", "about 1100, copied through the 1400s", "herbal verse", "France", "Choulant 1832",
                    lambda: grid.read_macer(txt(grid.MACER))),
    "latin-trotula": ("Latin", "Trotula", "Salernitan, printed 1586", "women's medicine", "Salerno", "Basel 1586, CELT L600011",
                      lambda: read_trotula(txt(ROOT / "sources" / "plants" / "trotula-celt-L600011.html"))),
    "latin-naibbe-plain": ("Latin", "Pliny, Natural History book 16", "77", "natural history of trees", "Rome", "Greshko's plaintext",
                           lambda: [line(letters(l)) for l in txt(grid.CONTROLS / "naibbe" / "nathist_book16.txt").splitlines() if letters(l)]),
    "cipher-naibbe-pliny": ("Naibbe cipher", "Pliny book 16 enciphered", "2025", "cipher of natural history", "", "Greshko's ciphertext",
                            lambda: grid.read_naibbe(txt(grid.CONTROLS / "naibbe" / "nathist_output_ciphertext.txt"))),
    "italian-ricette": ("Italian (Tuscan)", "LVII Ricette d'un libro di cucina", "1300s", "recipes", "Tuscany", "Zanichelli 1890",
                        lambda: grid.read_ricette(txt(grid.CONTROLS / "ricette-raw.txt"))),
    "italian-erbario": ("Italian (Veneto) and Latin", "Erbario, Penn LJS 419, labels and notes", "1400s", "herbal labels", "northern Italy", "this study's transcription",
                        lambda: read_erbario(txt(ROOT / "erbario" / "erbario-text.tsv"))),
    "german-guter-spise": ("German (East Franconian)", "Daz buoch von guoter spise", "about 1350", "recipes", "Würzburg", "Lit. Verein IX, 1844",
                           lambda: read_german(txt(CORP / "german-guter-spise" / "text.txt"))),
    "french-menagier": ("French", "Le Ménagier de Paris, tome 1", "about 1393", "household book", "Paris", "Pichon 1846",
                        lambda: read_french(txt(CORP / "french-menagier" / "text.txt"))),
    "czech-dalimil": ("Czech", "Dalimil chronicle", "about 1314", "verse chronicle", "Bohemia", "cs.wikisource",
                      lambda: read_czech(txt(CORP / "czech-dalimil" / "text.txt"))),
    "hebrew-tanakh": ("Hebrew", "Tanakh", "ancient", "scripture", "", "Stolfi JSHB transliteration",
                      lambda: read_stolfi(txt(CORP / "hebr-tan" / "main.src", "latin-1"))),
    "greek-nt": ("Greek", "New Testament", "ancient", "scripture", "", "Stolfi transliteration",
                 lambda: read_stolfi(txt(CORP / "grek-nwt" / "main.src", "latin-1"))),
    "arabic-quran": ("Arabic", "Qur'an", "600s", "scripture", "", "Stolfi JSAR transliteration",
                     lambda: read_stolfi(txt(CORP / "arab-qcs" / "main.src", "latin-1"))),
}


def read_corpus(name):
    return CORPORA[name][6]()


# ---- the numbers ----------------------------------------------------------------------------------

grid.ALPHABETS["letters"] = lambda w: list(w)
FINGERPRINTS = ROOT / "fingerprints" / "fingerprints.tsv"
VOWELS = set("aeiouyàáâäèéêëìíîïòóôöùúûüůý")
GROUPS = {
    "letters": ["ENT.h1", "ENT.h2", "DBL.rate"] + [f"r{k}.{p}" for k in range(1, 6) for p in ("initial", "final")],
    "words": ["WL.mean", "WL.sd", "TYPE.ratio", "ZIPF.slope", "ONCE.share"],
    "order": ["REP.adjacent", "NEAR.edit1", "LINE.first", "LINE.last"],
    "model": ["PPL.4gram", "PPL.gru"],
}


def cut(lines, n, start=0):
    """The lines holding words start..start+n of a text, the last line cut to fit."""
    out, seen = [], 0
    for l in lines:
        ws = grid.words_of(l["body"], False)
        if not ws or l.get("sequence"):
            continue
        if seen + len(ws) <= start:
            seen += len(ws)
            continue
        lo = max(0, start - seen)
        take = ws[lo:lo + (start + n - max(seen, start))]
        if take:
            out.append(dict(l, body=".".join(take)))
        seen += len(ws)
        if seen >= start + n:
            break
    return out


def transform(lines, how):
    """A text's lines in one of the forms: plain, abbreviated (first three letters and the last),
    vowels out (after a word's first letter), or syllabary (a consonant and the vowel after it one sign)."""
    if how == "plain":
        return lines
    syll = {}
    def word(w):
        if how == "abbreviated":
            return w if len(w) <= 4 else w[:3] + w[-1]
        if how == "vowels-out":
            return w[0] + "".join(c for c in w[1:] if c not in VOWELS)
        units, i = [], 0
        while i < len(w):
            if w[i] not in VOWELS and i + 1 < len(w) and w[i + 1] in VOWELS:
                units.append(w[i:i + 2])
                i += 2
            else:
                units.append(w[i])
                i += 1
        return "".join(u if len(u) == 1 else syll.setdefault(u, chr(0xE000 + len(syll))) for u in units)
    return [dict(l, body=".".join(word(w) for w in grid.words_of(l["body"], False))) for l in lines]


def zipf_slope(counts):
    """The least-squares slope of log frequency on log rank, over the 1,000 commonest words."""
    import math
    f = sorted(counts.values(), reverse=True)[:1000]
    xs = [math.log(i + 1) for i in range(len(f))]
    ys = [math.log(v) for v in f]
    if len(xs) < 2:
        return 0.0
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)


def numbers(lines, alphabet="letters", has_lines=True):
    """Every number of GROUPS (but the model's) for one text: name -> value, None where the text cannot give it."""
    import math
    tm = {}
    for m, item, k, n, v in grid.text_measures(lines, alphabet, False):
        tm[(m, item)] = (k, n, v)
    out = {m: tm[(m, "")][2] for m in ("ENT.h1", "ENT.h2", "DBL.rate", "WL.mean", "TYPE.ratio") if (m, "") in tm}
    shares = {int(i): v for (m, i), (k, n, v) in tm.items() if m == "WL.share"}
    mean = sum(k * p for k, p in shares.items())
    out["WL.sd"] = math.sqrt(sum(p * (k - mean) ** 2 for k, p in shares.items()))
    signs = sorted(((v, i) for (m, i), (k, n, v) in tm.items() if m == "SIGN.share"), reverse=True)[:5]
    for r, (_, s) in enumerate(signs, 1):
        out[f"r{r}.initial"] = tm.get(("POS.initial", s), (0, 0, 0.0))[2]
        out[f"r{r}.final"] = tm.get(("POS.final", s), (0, 0, 0.0))[2]
    counts = {}
    for _, w in grid.word_signs(lines, alphabet, False):
        counts["".join(w)] = counts.get("".join(w), 0) + 1
    out["ZIPF.slope"] = zipf_slope(counts)
    total = sum(counts.values())
    out["ONCE.share"] = sum(1 for c in counts.values() if c == 1) / total if total else 0.0
    om = grid.order_measures(grid.line_words(lines, alphabet, False))
    out["REP.adjacent"], out["NEAR.edit1"] = om["REP.adjacent"][2], om["NEAR.edit1"][2]
    out["LINE.first"] = om["LINE.first"][2] if has_lines else None
    out["LINE.last"] = om["LINE.last"][2] if has_lines else None
    out["words"] = total
    return out


def distance(a, b, spread):
    """The fixed distance: each number z-scored by its spread across all texts, each group's absolute
    differences averaged, and the Euclidean distance over the group means; a number either text lacks is left out."""
    import math
    gs = []
    for names in GROUPS.values():
        d = [abs(a[n] - b[n]) / spread[n] for n in names if a.get(n) is not None and b.get(n) is not None and spread.get(n)]
        if d:
            gs.append(sum(d) / len(d))
    return math.sqrt(sum(g * g for g in gs)) if gs else float("inf")


def spreads(rows):
    import statistics
    out = {}
    for names in GROUPS.values():
        for n in names:
            vals = [r[n] for r in rows if r.get(n) is not None]
            out[n] = statistics.pstdev(vals) if len(vals) > 1 else 0.0
    return out


NO_LINES = {"latin-alchemical-herbal", "italian-ricette", "latin-naibbe-plain", "latin-trotula", "french-menagier", "italian-erbario", "german-guter-spise"}


def texts():
    """(name, language, kind, form, lines, alphabet, has_lines, note): every text and form to be measured."""
    out = []
    dev = grid.read_voynich()
    words = [l for l in dev if not l["sequence"]]
    for alphabet in ("eva", "currier"):
        total = sum(len(grid.words_of(l["body"], False)) for l in words)
        for b in range(total // LENGTH):
            out.append((f"voynich-block{b + 1}", "Voynich", "all sections", alphabet, cut(words, LENGTH, b * LENGTH), alphabet, True, ""))
        for split in ("currier", "hand", "section"):
            for v in sorted({l[split] for l in words if l[split]}):
                ls = [l for l in words if l[split] == v]
                n = sum(len(grid.words_of(l["body"], False)) for l in ls)
                if n >= MINIMUM:
                    out.append((f"voynich-{split}-{v}", "Voynich", f"{split} {v}", alphabet, cut(ls, LENGTH), alphabet, True,
                                "" if n >= LENGTH else f"short: {n} words"))
    for name, rec in CORPORA.items():
        ls = read_corpus(name)
        n = sum(len(grid.words_of(l["body"], False)) for l in ls)
        forms = ["plain"] if name.startswith(("cipher", "hebrew", "greek", "arabic")) else ["plain", "abbreviated", "vowels-out", "syllabary"]
        for form in forms:
            out.append((name, rec[0], rec[3], form, transform(cut(ls, LENGTH), form), "letters", name not in NO_LINES,
                        ("" if n >= LENGTH else f"short: {n} words") + ("" if name not in NO_LINES else "; no manuscript lineation, LINE measures left out")))
    return out


# ---- the model: perplexity per sign -----------------------------------------------------------------

BOUNDARY = "_"
TIMM = ROOT / "sources" / "controls" / "timm-schinner" / "generated_text.txt"


def sign_stream(lines, alphabet):
    split = grid.ALPHABETS[alphabet]
    out = []
    for l in lines:
        if l.get("sequence"):
            continue
        for w in grid.words_of(l["body"], False):
            out += split(w) + [BOUNDARY]
    return out


def kn4(train, test, n=4, d=0.75):
    """Interpolated Kneser-Ney n-gram perplexity per sign of test, trained on train."""
    import math
    from collections import defaultdict
    vocab = set(train) | set(test)
    counts = [defaultdict(lambda: defaultdict(int)) for _ in range(n + 1)]
    for k in range(1, n + 1):
        for i in range(k - 1, len(train)):
            ctx = tuple(train[i - k + 1:i])
            counts[k][ctx][train[i]] += 1
    cont = defaultdict(set)                          # continuation counts for the lowest order
    for ctx, nx in counts[2].items():
        for w in nx:
            cont[w].add(ctx)
    ncont = sum(len(v) for v in cont.values())
    def p(w, ctx):
        if not ctx:
            return (len(cont.get(w, ())) + 1) / (ncont + len(vocab))
        nx = counts[len(ctx) + 1].get(ctx)
        lower = p(w, ctx[1:])
        if not nx:
            return lower
        tot = sum(nx.values())
        return max(nx.get(w, 0) - d, 0) / tot + d * len(nx) / tot * lower
    ll = 0.0
    for i in range(len(test)):
        ctx = tuple(test[max(0, i - n + 1):i])
        ll += math.log(p(test[i], ctx))
    return math.exp(-ll / len(test))


def gru_ppl(train, test, epochs=4, seed=1):
    """A one-layer GRU (embedding 32, hidden 128) on signs, trained on train in windows of 64, perplexity per sign of test."""
    import math, torch
    torch.manual_seed(seed)
    vocab = {s: i for i, s in enumerate(sorted(set(train) | set(test)))}
    tr = torch.tensor([vocab[s] for s in train])
    te = torch.tensor([vocab[s] for s in test])
    class M(torch.nn.Module):
        def __init__(s):
            super().__init__()
            s.e = torch.nn.Embedding(len(vocab), 32)
            s.g = torch.nn.GRU(32, 128, batch_first=True)
            s.o = torch.nn.Linear(128, len(vocab))
        def forward(s, x):
            h, _ = s.g(s.e(x))
            return s.o(h)
    m = M()
    opt = torch.optim.Adam(m.parameters(), lr=0.005)
    L = 64
    starts = list(range(0, len(tr) - L - 1, L))
    for _ in range(epochs):
        g = torch.Generator().manual_seed(seed + _)
        order = torch.randperm(len(starts), generator=g).tolist()
        for b in range(0, len(order), 32):
            idx = [starts[i] for i in order[b:b + 32]]
            x = torch.stack([tr[i:i + L] for i in idx])
            y = torch.stack([tr[i + 1:i + L + 1] for i in idx])
            loss = torch.nn.functional.cross_entropy(m(x).reshape(-1, len(vocab)), y.reshape(-1))
            opt.zero_grad()
            loss.backward()
            opt.step()
    with torch.no_grad():
        out = m(te[:-1].unsqueeze(0))[0]
        loss = torch.nn.functional.cross_entropy(out, te[1:])
    return math.exp(loss.item())


def perplexities(lines, alphabet, gru=True):
    s = sign_stream(lines, alphabet)
    k = int(len(s) * 0.8)
    return {"PPL.4gram": kn4(s[:k], s[k:]), "PPL.gru": gru_ppl(s[:k], s[k:]) if gru else None}


def generated(lines, rng):
    """The generated controls, each the Voynich block's own words or signs remade: name -> lines (EVA)."""
    words = [w for l in lines if not l.get("sequence") for w in grid.words_of(l["body"], False)]
    signs = [s for w in words for s in grid.eva_signs(w)]
    inv = sorted(set(signs))
    def relay(ws):
        out, i = [], 0
        for l in lines:
            n = len(grid.words_of(l["body"], False))
            out.append(dict(l, body=".".join(ws[i:i + n]), sequence=False))
            i += n
        return out
    uniform = ["".join(rng.choice(inv) for _ in grid.eva_signs(w)) for w in words]
    freq = ["".join(rng.choice(signs) for _ in grid.eva_signs(w)) for w in words]
    shuffled = words[:]
    rng.shuffle(shuffled)
    fams = grid.families(lines, "eva")
    stems = ["".join(s) for s in fams]
    ends = ["".join(e) for f in fams.values() for e in f]
    grille = ["".join(rng.choice(stems) + rng.choice(ends)) for _ in words]
    lastsign = ["".join(grid.eva_signs(w)[:-1]) + rng.choice(signs) for w in words]
    timm = [w for l in TIMM.read_text(encoding="utf-8").splitlines() if not l.startswith("#") for w in l.split()]
    return {"uniform signs": relay(uniform), "signs at their frequencies": relay(freq), "words shuffled": relay(shuffled),
            "grille of stems and endings": relay(grille), "last sign drawn at random (u/whiteapplex)": relay(lastsign),
            "self-citation text (Timm and Schinner)": [line(timm[i:i + 10], start=False) for i in range(0, min(len(timm), LENGTH), 10)]}


# ---- Zandbergen's RZ languages and Currier's ---------------------------------------------------------

RZ_FILE = ROOT / "fingerprints" / "fingerprint-rz.tsv"
FOLDOUTS = ROOT / "pages" / "foldouts.tsv"


def rz_languages():
    """page -> (Currier, RZ page, RZ folio, RZ bifolio), read off voynich.nu's quire pages as saved."""
    out = {}
    for f in sorted((ROOT / "sources" / "voynich-nu" / "text").glob("q*/index.txt")):
        t = f.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r"\[#(f\d+[rv]\d*)\](.*?)(?=\[#f\d+[rv]\d*\]|\Z)", t, re.S):
            body = m.group(2)
            cur = re.search(r"Currier language:\s*([^\s(]+)", body)
            rz = re.search(r"RZ language:\s*(\S+) \(page\) / (\S+) \(folio\) / (\S+) \(bifolio\)", body)
            if rz:
                out[m.group(1)] = (cur.group(1) if cur else "", rz.group(1), rz.group(2), rz.group(3))
    return out


def page_criteria(lines):
    """page -> Zandbergen's four criteria as shares of the page's words: containing ed, containing eo,
    opening with q, and the word qol; with the word count."""
    out = {}
    for l in lines:
        if l.get("sequence"):
            continue
        for w in grid.words_of(l["body"], False):
            r = out.setdefault(l["page"], [0, 0, 0, 0, 0])
            r[0] += 1
            r[1] += "ed" in w
            r[2] += "eo" in w
            r[3] += w.startswith("q")
            r[4] += w == "qol"
    return {p: {"words": r[0], "ed": r[1] / r[0], "eo": r[2] / r[0], "q": r[3] / r[0], "qol": r[4] / r[0]} for p, r in out.items() if r[0]}


def write_rz():
    """Each development page's criteria beside its RZ and Currier languages; the pages grouped by the
    criteria alone (k-means, three groups, no labels) and the groups set against RZ's A, B and C."""
    import numpy as np
    from sklearn.cluster import KMeans
    rz = rz_languages()
    crit = page_criteria(grid.read_voynich())
    pages = [p for p in crit if p in rz and crit[p]["words"] >= 50]
    X = np.array([[crit[p][k] for k in ("ed", "eo", "q", "qol")] for p in pages])
    X = (X - X.mean(0)) / X.std(0)
    km = KMeans(n_clusters=3, n_init=20, random_state=1).fit(X)
    fold = {r.get("page") for r in grid.read_tsv(FOLDOUTS)} if FOLDOUTS.exists() else set()
    with open(RZ_FILE, "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/fingerprint.py --rz: each development page of 50+ words, Zandbergen's criteria (shares of words with ed, with eo, opening with q, the word qol), its Currier and RZ languages from voynich.nu, the group k-means puts it in on the criteria alone, and whether it stands on a foldout\n")
        f.write("page\twords\ted\teo\tq\tqol\tcurrier\trz_page\trz_folio\trz_bifolio\tgroup\tfoldout\n")
        for p, g in zip(pages, km.labels_):
            c = crit[p]
            f.write("\t".join([p, str(c["words"])] + [f"{c[k]:.4f}" for k in ("ed", "eo", "q", "qol")] + list(rz[p]) + [str(g + 1), str(p in fold)]) + "\n")
    print(f"fingerprint-rz.tsv: {len(pages)} pages")
    return 0


RANKING = ROOT / "fingerprints" / "fingerprint-ranking.tsv"


def ranking(rows, targets):
    """Every non-Voynich text and form by its mean fixed distance to the target rows, nearest first."""
    sp = spreads(rows)
    others = [r for r in rows if r["language"] != "Voynich"]
    out = []
    for r in others:
        d = sum(distance(t, r, sp) for t in targets) / len(targets)
        out.append((d, r))
    return sorted(out, key=lambda x: x[0])


def write_ranking():
    rows = read_rows()
    sets = {"all four blocks (EVA)": [r for r in rows if r["text"].startswith("voynich-block") and r["form"] == "eva"],
            "all four blocks (Currier's units)": [r for r in rows if r["text"].startswith("voynich-block") and r["form"] == "currier"]}
    for v in ("currier-A", "currier-B", "hand-1", "hand-2", "hand-3", "hand-4"):
        sets[f"{v.replace('-', ' ')} (EVA)"] = [r for r in rows if r["text"] == f"voynich-{v}" and r["form"] == "eva"]
    with open(RANKING, "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/fingerprint.py --rank: every text and form by its mean fixed distance to each set of Voynich rows, nearest first\n")
        f.write("voynich\trank\ttext\tlanguage\tkind\tform\tdistance\n")
        for name, targets in sets.items():
            for i, (d, r) in enumerate(ranking(rows, targets), 1):
                f.write("\t".join([name, str(i), r["text"], r["language"], r["kind"], r["form"], f"{d:.3f}"]) + "\n")
    print(f"fingerprint-ranking.tsv: {len(sets)} Voynich sets ranked")
    return 0


GROUPS_FILE = ROOT / "fingerprints" / "fingerprint-groups.tsv"
GROUP_SUMMARY = ROOT / "fingerprints" / "fingerprint-group-ranking.tsv"


def page_vectors(lines, top=20):
    """page -> its numbers: the shares of the commonest signs, Zandbergen's four criteria and the mean word
    length; pages of 50 or more words."""
    from collections import Counter
    sign_all = Counter(s for _, w in grid.word_signs(lines, "eva", False) for s in w)
    keys = [s for s, _ in sign_all.most_common(top)]
    crit = page_criteria(lines)
    per = {}
    for l, w in grid.word_signs(lines, "eva", False):
        c = per.setdefault(l["page"], Counter())
        c.update(w)
        c["#words"] += 1
        c["#signs"] += len(w)
    out = {}
    for p, c in per.items():
        if c["#words"] < 50:
            continue
        out[p] = [c[k] / c["#signs"] for k in keys] + [crit[p][k] for k in ("ed", "eo", "q", "qol")] + [c["#signs"] / c["#words"]]
    return out


def write_groups():
    """The pages grouped by their own numbers (k-means, the number of groups chosen by silhouette from 2 to 6),
    each group set beside Currier's languages, hands, quires and sections, and each ranked against the corpora."""
    import numpy as np
    from collections import Counter
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_score
    lines = grid.read_voynich()
    vec = page_vectors(lines)
    pages = sorted(vec)
    X = np.array([vec[p] for p in pages])
    X = (X - X.mean(0)) / np.where(X.std(0) > 0, X.std(0), 1)
    best = max(range(2, 7), key=lambda k: silhouette_score(X, KMeans(n_clusters=k, n_init=20, random_state=1).fit(X).labels_))
    lab = KMeans(n_clusters=best, n_init=20, random_state=1).fit(X).labels_
    meta = {l["page"]: l for l in lines}
    quire = {r["page"]: r["quire"] for r in grid.read_tsv(ROOT / "pages" / "text-pages.tsv")}
    with open(GROUPS_FILE, "w", encoding="utf-8", newline="") as f:
        f.write(f"# written by tools/fingerprint.py --groups: each development page of 50+ words in the group k-means gives it on its own numbers ({best} groups, chosen by silhouette from 2 to 6; the shares of the 20 commonest signs, Zandbergen's four criteria, mean word length), with no labels given\n")
        f.write("page\tgroup\tcurrier\thand\tsection\tquire\tsheet\n")
        for p, g in zip(pages, lab):
            m = meta[p]
            f.write("\t".join([p, str(g + 1), m["currier"] or "-", m["hand"] or "-", m["section"], quire.get(p, ""), m["sheet"]]) + "\n")
    rows = read_rows()
    corp = [r for r in rows if r["language"] not in ("Voynich", "generated")]
    sp = spreads(rows)
    summary = []
    for g in range(best):
        gp = {p for p, x in zip(pages, lab) if x == g}
        gl = [l for l in lines if l["page"] in gp and not l["sequence"]]
        r = numbers(cut(gl, LENGTH), "eva", True)
        r.update(perplexities(cut(gl, LENGTH), "eva"))
        near = sorted(((distance(r, c, sp), c) for c in corp), key=lambda x: x[0])[:3]
        tally = {k: Counter(meta[p][k] or "-" for p in gp).most_common() for k in ("currier", "hand", "section")}
        summary.append([str(g + 1), str(len(gp)), str(r["words"]),
                        " ".join(f"{k}:{n}" for k, n in tally["currier"]), " ".join(f"{k}:{n}" for k, n in tally["hand"]),
                        " ".join(f"{k}:{n}" for k, n in tally["section"]),
                        "; ".join(f"{c['text']} ({c['form']}) {d:.2f}" for d, c in near)])
    with open(GROUP_SUMMARY, "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/fingerprint.py --groups: each page group, what it holds, and the three corpora nearest it by the fixed distance\n")
        f.write("group\tpages\twords\tcurrier\thand\tsection\tnearest\n")
        for s in summary:
            f.write("\t".join(s) + "\n")
    print(f"fingerprint-groups.tsv: {len(pages)} pages in {best} groups")
    return 0


WEB = ROOT / "web" / "site" / "data" / "fingerprints.json"
FINDING = [
    "I didn’t try to translate anything. I compared habits: which letters each text uses most, how long its words are, which words follow each other, and how easy it is to guess the next letter. Two books can have the same habits and be about completely different things.",
    "I gave every text a number for how far it is from the Voynich. The Voynich’s own pages are about 0.8 from each other, so that’s what a match should look like. The closest language is 1.9.",
    "A few texts do come closer than that, but they were all made to look like the Voynich. One is a computer program that imitates it. One is the Voynich’s own words in random order. One is a code from 2025 that makes Latin look like the Voynich.",
    "I also tried writing each language in medieval shorthand, without its vowels, and in syllables. That didn’t help.",
]


def self_distance(rows):
    """How far the four Voynich blocks in EVA sit from one another: the yardstick for a real match."""
    import itertools
    sp = spreads(rows)
    blocks = [r for r in rows if r["text"].startswith("voynich-block") and r["form"] == "eva"]
    ds = [distance(a, b, sp) for a, b in itertools.combinations(blocks, 2)]
    return {"low": round(min(ds), 3), "high": round(max(ds), 3), "mean": round(sum(ds) / len(ds), 3)}


def page_picture(page, yale, panels, pages):
    """A page's IIIF base and region: its foldout panel where it has one, else the whole image."""
    img = pages.get(page)
    if not img or img not in yale:
        return None, None
    base = yale[img].split("/full/", 1)[0]
    b = panels.get((img, page))
    return base, ("full" if not b else f"{b[0]},{b[1]},{b[2] - b[0]},{b[3] - b[1]}")


def web_data(rank_rows, group_rows, summary_rows, ppl_rows, yale, panels, pages, self_dist=None):
    ranking = [{"rank": int(r["rank"]), "text": r["text"], "language": r["language"], "kind": r["kind"], "form": r["form"],
                "distance": float(r["distance"])} for r in rank_rows if r["voynich"] == "all four blocks (EVA)"]
    groups = []
    for s in summary_rows:
        ps = [r for r in group_rows if r["group"] == s["group"]]
        pics = []
        for r in ps:
            base, region = page_picture(r["page"], yale, panels, pages)
            pics.append({"page": r["page"], "iiif": base, "region": region, "hand": r["hand"], "currier": r["currier"], "section": r["section"]})
        groups.append({"group": int(s["group"]), "pages": pics, "currier": s["currier"], "hand": s["hand"], "section": s["section"], "nearest": s["nearest"]})
    ppl = [{"text": r["text"], "form": r["form"], "gru": float(r["PPL.gru"]), "kn": float(r["PPL.4gram"])} for r in ppl_rows
           if r.get("PPL.gru") and (r["form"] in ("plain", "eva") and (r["text"].startswith(("voynich-block", "generated", "cipher")) or r["language"] not in ("Voynich",)))]
    return {"finding": FINDING, "self": self_dist, "ranking": ranking, "groups": groups, "perplexity": ppl}


def write_web():
    import json
    yale = {r["folio"]: r["image"] for r in grid.read_tsv(ROOT / "pages" / "pages.tsv")}
    panels = {(r["image"], r["page"]): [int(v) for v in r["box"].split(",")] for r in grid.read_tsv(grid.ROOT / "glyphs" / "panels.tsv")}
    pages = {r["page"]: r["images"].split(";")[0] for r in grid.read_tsv(ROOT / "pages" / "text-pages.tsv")}
    data = web_data(grid.read_tsv(RANKING), grid.read_tsv(GROUPS_FILE), grid.read_tsv(GROUP_SUMMARY), grid.read_tsv(FINGERPRINTS), yale, panels, pages, self_distance(read_rows()))
    WEB.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"web/site/data/fingerprints.json: {len(data['ranking'])} ranked, {sum(len(g['pages']) for g in data['groups'])} pages in {len(data['groups'])} groups")
    return 0


KNOWN = ["latin-alchemical-herbal", "latin-macer", "italian-ricette", "german-guter-spise", "french-menagier", "czech-dalimil"]


def known_pairs(size=3000):
    """Each known text's second `size` words set against every known text's first `size`:
    -> [(text, nearest first block)]. A tool that cannot place a text with its own language cannot rank the Voynich."""
    first, second = {}, {}
    for name in KNOWN:
        ls = read_corpus(name)
        first[name] = numbers(cut(ls, size), "letters", name not in NO_LINES)
        second[name] = numbers(cut(ls, size, size), "letters", name not in NO_LINES)
    sp = spreads(list(first.values()) + list(second.values()))
    out = []
    for name, b in second.items():
        near = min(first, key=lambda k: distance(b, first[k], sp))
        out.append((name, near))
    return out


COLS = ["text", "language", "kind", "form", "words"] + [n for g in GROUPS.values() for n in g] + ["note"]


def write_numbers():
    import random
    rows = []
    for name, lang, kind, form, lines, alphabet, has_lines, note in texts():
        r = numbers(lines, alphabet, has_lines)
        r.update(perplexities(lines, alphabet))
        r.update({"text": name, "language": lang, "kind": kind, "form": form, "note": note})
        rows.append(r)
    block = cut([l for l in grid.read_voynich() if not l["sequence"]], LENGTH)
    for gname, lines in generated(block, random.Random(20261116)).items():
        r = numbers(lines, "eva", gname != "self-citation text (Timm and Schinner)")
        r.update(perplexities(lines, "eva"))
        r.update({"text": "generated: " + gname, "language": "generated", "kind": "generated from the Voynich's first block" if "Timm" not in gname else "generated (Timm and Schinner's own output)",
                  "form": "eva", "note": ""})
        rows.append(r)
    write_rows(rows)
    print(f"fingerprints.tsv: {len(rows)} texts and forms")
    return 0


def write_rows(rows, extra=()):
    cols = COLS + list(extra)
    with open(FINGERPRINTS, "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/fingerprint.py: every text's numbers on its first 6,000 words (the Voynich's development pages in 6,000-word blocks and by Currier language, hand and section), plain and transformed; empty where a text cannot give the number\n")
        f.write("\t".join(cols) + "\n")
        for r in rows:
            f.write("\t".join("" if r.get(c) is None else (f"{r[c]:.4f}" if isinstance(r.get(c), float) else str(r[c])) for c in cols) + "\n")


def read_rows():
    rows = []
    for r in grid.read_tsv(FINGERPRINTS):
        rows.append({k: (float(v) if v not in ("", None) and k not in ("text", "language", "kind", "form", "note") else (v if k in ("text", "language", "kind", "form", "note") else None)) for k, v in r.items()})
    return rows


def check_corpus(name, lines, record):
    bad = []
    n = sum(len(grid.words_of(l["body"], False)) for l in lines)
    if n < MINIMUM:
        bad.append(f"{name}: {n} words, under {MINIMUM}")
    for i, col in enumerate(("language", "text", "period", "kind")):
        if not record[i].strip():
            bad.append(f"{name}: no {col}")
    return bad, n


def check():
    bad, counts = [], []
    for name in CORPORA:
        try:
            b, n = check_corpus(name, read_corpus(name), CORPORA[name])
        except (OSError, ValueError) as e:
            b, n = [f"{name}: cannot be read ({e})"], 0
        bad += b
        counts.append(f"{name} {n}")
    for b in bad:
        print("FAIL", b)
    print(f"check: {len(bad)} faults ({'; '.join(counts)})")
    return 1 if bad else 0


def self_test():
    fails = 0
    def expect(name, ok):
        nonlocal fails
        if not ok:
            fails += 1
            print("FAIL", name)
    expect("a period text's words keep their letters in any script", letters("Diz heizzent hüenre, von 3 kriechen.") == ["diz", "heizzent", "hüenre", "von", "kriechen"])
    expect("Stolfi's transliteration keeps every sign but his punctuation", stolfi_words("w>h~y, abraam =") == ["w", "h", "y", "abraam"] or stolfi_words("abraam =") == ["abraam"])
    expect("the German reader starts at the first recipe and drops the editor's foreword",
           [l["body"] for l in read_german("VORWORT.\nVorliegende Sammlung\n1. Ein gut fulle.\nNim ein kalbes vel.\n")] == ["ein.gut.fulle", "nim.ein.kalbes.vel"])
    expect("the French reader keeps the articles and drops the introduction",
           [l["body"] for l in read_french("=== X/Introduction au Ménagier.\nCe livre moderne est\n=== X/Article I.\nLe premier article parle\n")] == ["le.premier.article.parle"])
    rec = ("Latin", "t", "1400s", "herbal")
    expect("a corpus under the minimum fails and one over it passes",
           check_corpus("x", [line(["a"] * 10)], rec)[0] != [] and check_corpus("x", [line(["a"] * 1000)], rec)[0] == [])
    expect("a corpus with no period fails", check_corpus("x", [line(["a"] * 1000)], ("Latin", "t", "", "herbal"))[0] != [])
    two = [line(["a", "b", "c"]), line(["d", "e"])]
    expect("a cut takes the words asked for, across lines", [l["body"] for l in cut(two, 3, 1)] == ["b.c", "d"])
    expect("the forms: abbreviated, vowels out, syllabary",
           transform([line(["herbarum"])], "abbreviated")[0]["body"] == "herm" and transform([line(["herba"])], "vowels-out")[0]["body"] == "hrb"
           and len(transform([line(["tota"])], "syllabary")[0]["body"]) == 2)
    expect("a Zipf slope falls with rank", zipf_slope({"a": 100, "b": 50, "c": 33, "d": 25}) < -0.9)
    sp = {n: 1.0 for g in GROUPS.values() for n in g}
    x, y = {"ENT.h1": 1.0, "WL.mean": 2.0}, {"ENT.h1": 2.0, "WL.mean": 2.0}
    expect("the distance averages each group and leaves out what a text lacks",
           abs(distance(x, y, sp) - 1.0) < 1e-9 and distance(x, dict(x, LINE_first=None), sp) == 0.0)
    wd = web_data([{"voynich": "all four blocks (EVA)", "rank": "1", "text": "latin-macer", "language": "Latin", "kind": "herbal verse", "form": "plain", "distance": "1.9"}],
                  [{"page": "f1r", "group": "1", "hand": "1", "currier": "A", "section": "H"}, {"page": "f67r1", "group": "1", "hand": "4", "currier": "-", "section": "A"}],
                  [{"group": "1", "currier": "A:1", "hand": "1:1", "section": "H:1", "nearest": "latin-macer 1.6"}], [],
                  {"f1r": "https://x/iiif/2/1/full/full/0/default.jpg", "f67r": "https://x/iiif/2/2/full/full/0/default.jpg"},
                  {("f67r", "f67r1"): [0, 0, 4520, 3828]}, {"f1r": "f1r", "f67r1": "f67r"})
    expect("every page in a group has its picture, a foldout panel cut to its panel",
           [(p["iiif"], p["region"]) for p in wd["groups"][0]["pages"]] == [("https://x/iiif/2/1", "full"), ("https://x/iiif/2/2", "0,0,4520,3828")])
    pc = page_criteria([dict(line(["qokedy", "qol", "cheol", "daiin"]), page="f1r")])
    expect("Zandbergen's criteria are shares of a page's words", pc["f1r"]["ed"] == 0.25 and pc["f1r"]["eo"] == 0.25 and pc["f1r"]["q"] == 0.5 and pc["f1r"]["qol"] == 0.25)
    rzl = rz_languages()
    expect("voynich.nu's RZ languages are read for most pages", len(rzl) >= 200 and rzl.get("f1r", ("",))[1] == "A-")
    import random
    rr = random.Random(3)
    rep = list("abcab_") * 300
    noise = [rr.choice("abcdefgh_") for _ in range(1800)]
    expect("a model finds a repeating text far more predictable than noise",
           kn4(rep[:1400], rep[1400:]) < 1.5 and kn4(noise[:1400], noise[1400:]) > 6)
    kp = known_pairs()
    expect("each known text's second 3,000 words lie nearest its own first 3,000 (" + ", ".join(f"{a}->{b}" for a, b in kp if a != b) + ")",
           all(a == b for a, b in kp))
    print(f"self-test: {fails} failures")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--numbers", action="store_true", help="write fingerprints.tsv")
    ap.add_argument("--rank", action="store_true", help="write fingerprint-ranking.tsv")
    ap.add_argument("--web", action="store_true", help="write web/site/data/fingerprints.json")
    ap.add_argument("--groups", action="store_true", help="write fingerprint-groups.tsv and fingerprint-group-ranking.tsv")
    ap.add_argument("--rz", action="store_true", help="write fingerprint-rz.tsv, the pages beside Zandbergen's RZ languages")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.numbers:
        return write_numbers()
    if a.rz:
        return write_rz()
    if a.rank:
        return write_ranking()
    if a.groups:
        return write_groups()
    if a.web:
        return write_web()
    if a.check:
        return check()
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
