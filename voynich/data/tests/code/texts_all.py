"""One loader for the tests of 22 December 2026, evening. Every text is a list of pages, a page a list of lines, a line a list of words.
Voynich: ZL, Takahashi (IT) and the reference copy (RF), development pages, paragraph text. FOLDER/ud2: Universal Dependencies, old
languages; FOLDER/bible/x: Bible corpus; FOLDER/rem: German manuscripts with their real lines. Texts without lines are cut every 8 words
and paged every 23 lines."""
import collections, html, importlib, mmap, pathlib, re, sys, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
R = importlib.import_module("long-words-why").R
DEV = {l["page"] for l in R}
CUR = {l["page"]: l["currier"] for l in R}
WORKING_PAGES = frozenset(r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development")
assert DEV <= WORKING_PAGES


def working_lines(path, pages):
    """Select only working page IDs before reading a line of the combined copy."""
    if not pages or not pages <= WORKING_PAGES:
        raise ValueError("Choose working pages only")
    prefix = rb"(?m)^<(?:" + b"|".join(re.escape(p.encode()) for p in sorted(pages)) + rb")\.[^\r\n]*"
    with path.open("rb") as f:
        if not f.seek(0, 2):
            return
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
            for m in re.finditer(prefix, data):
                yield m[0].decode("utf-8", errors="replace")


def copy(name):
    """Lines as dicts: page, w, start and end of a paragraph."""
    if name == "ZL":
        return [{"page": l["page"], "w": l["w"], "start": l["start"], "end": l["end"]} for l in R]
    out = []
    f = {"IT": "IT2a-n.txt", "RF": "RF1b-e.txt"}[name]
    for t in working_lines(grid.ROOT / "sources/voynich-nu/data" / f, DEV):
        q = re.match(r"<([^.>]+)\.([^,>]+),([^>]*)>\s*(.*)", t)
        if q and q.group(1) in DEV and "P" in q.group(3)[:3]:
            w = [x for x in grid.words_of(grid.clean(q.group(4)), False) if x]
            if w:
                out.append({"page": q.group(1), "w": w, "start": "<%>" in q.group(4), "end": "<$>" in q.group(4)})
    return out


def pages(L):
    g = collections.OrderedDict()
    for l in L:
        g.setdefault(l["page"], []).append(l["w"])
    return list(g.values())


def norm(w):
    return "".join(c for c in unicodedata.normalize("NFD", html.unescape(w).lower())
                   if unicodedata.category(c)[0] == "L" and not unicodedata.combining(c))


def cut(ws, n=26000):
    ws = ws[:n]
    L = [ws[i:i + 8] for i in range(0, len(ws), 8)]
    return [L[i:i + 23] for i in range(0, len(L), 23)]


def ud(folder):
    """Surface words, so a word written as one stays one. Icelandic: only texts before 1550."""
    T = collections.defaultdict(list)
    for f in sorted((pathlib.Path(folder) / "ud2").glob("*.conllu"), key=lambda p: ("train" not in p.name, p.name)):
        lang = f.name.split("--")[0][3:].rsplit("-", 1)[0].replace("_", " ")
        skip, keep = 0, True
        for l in f.read_text(encoding="utf-8").splitlines():
            if l.startswith("# sent_id") and "Icelandic" in lang:
                y = re.search(r"(1[0-9]{3})", l)
                keep = bool(y) and int(y.group(1)) < 1550
            c = l.split("\t")
            if len(c) < 2 or not keep:
                continue
            m = re.match(r"(\d+)-(\d+)$", c[0])
            if m:
                skip = int(m.group(2))
            elif not c[0].isdigit() or int(c[0]) <= skip:
                continue
            else:
                skip = 0
            w = norm(c[1])
            if w:
                T[lang].append(w)
            if m is None:
                continue
        T[lang] = T[lang]
    return {k: cut(v) for k, v in T.items() if len(v) > 3000}


def bible(folder):
    out = {}
    for f in sorted((pathlib.Path(folder) / "bible" / "x").rglob("*.xml")):
        if f.stem in ("Thai", "Japanese", "Chinese"):
            continue
        v = re.findall(r"<seg id=.b\.(\w+)\.[^>]*>([^<]*)<", f.read_text(encoding="utf-8", errors="replace"))
        i = next((i for i, (b, _) in enumerate(v) if b == "MAR"), 0)
        t = unicodedata.normalize("NFC", " ".join(x for _, x in v[i:])).lower()
        out["Bible, " + f.stem] = cut("".join(c if unicodedata.category(c)[0] in "LM" else " " for c in t).split())
    return out


def rem(folder):
    """German manuscripts, P prose and V verse, real lines, words split over a line left out."""
    out = {}
    for f in sorted((pathlib.Path(folder) / "rem").glob("*.xml")):
        t = f.read_text(encoding="utf-8")
        g = re.search(r"<genre>([A-Z]+)", t)
        if not g or g.group(1) not in "PV":
            continue
        D, at = [], {}
        for m in re.finditer(r"<tok_dipl id=\"(\w+)\"[^>]*utf=\"([^\"]*)\"", t):
            at[m.group(1)] = len(D)
            D.append("" if "=" in m.group(2) else norm(m.group(2)))
        L = []
        for a in re.findall(r"<line [^>]*range=\"([^\"]+)\"", t):
            a = a.split("..")
            if a[0] in at and a[-1] in at:
                w = [x for x in D[at[a[0]]:at[a[-1]] + 1] if x]
                if w:
                    L.append(w)
        if len(L) > 400:
            out[f"{g.group(1)} {re.search(r'<text>([^<]*)', t).group(1)} ({f.stem})"] = [L[i:i + 23] for i in range(0, len(L), 23)]
    return out


if __name__ == "__main__":
    for n in ("ZL", "IT", "RF"):
        L = copy(n)
        print(n, len(L), "lines", sum(len(l["w"]) for l in L), "words", sum(l["start"] for l in L), "paragraphs")
    for f in (ud, bible, rem):
        T = f(sys.argv[1])
        print(f.__name__, len(T))
        for k, p in list(T.items())[:18]:
            print("  ", k[:50].ljust(52), sum(len(l) for q in p for l in q), " ".join(p[1][1]))
