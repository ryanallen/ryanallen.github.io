"""plant-names-key.py on every working plant page anyone has named a plant for.

    python -X utf8 voynich/tools/plant-names-all.py          writes meaning/plant-names-all.tsv

plants/plants-proposed.tsv holds 239 published guesses for 120 drawings, by Edith Sherwood, Dana Scott, Theodore Petersen, Philip Marshall
and others. A page's names are the plant's Latin names in its guesses, the genus and the species each alone, and for plants on the lists of
plant-names-key.py their names of the time. Two sets: every guess, a page counting as named right if any of its names is; and Sherwood's
guesses alone. The made-up pages are named right for a quarter, a sixth or a tenth of the pages, to see how few right guesses are enough.
"""
import csv, importlib, multiprocessing as mp, pathlib, random, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
K = importlib.import_module("plant-names-key")
ROOT, ABC = K.ROOT, K.ABC
SKIP = {"with", "from", "like", "hand", "rooted", "orchid", "listed", "rosaceae", "violaceae", "banana", "broccoli", "yams"}


def names_of(text, T, N):
    out = set()
    for part in re.findall(r"\(([^)]*)\)", text) + re.findall(r"\b([A-Z][a-z]+ [a-z]{4,})\b", text):
        out |= {w for w in re.findall(r"[A-Za-z]{4,}", part) if w.lower() not in SKIP}
    if re.fullmatch(r"[A-Z][a-z]{4,}", text):
        out.add(text)
    for k, v in N.items():
        if k in text.lower():
            out |= set(v)
    return {T.norm(n).replace("w", "vv").replace("k", "c").replace("y", "i").replace("j", "i") for n in out}


def pages(who):
    T, A = importlib.import_module("texts_all"), importlib.import_module("anchors")
    N = {k.lower(): (v.split() if isinstance(v, str) else list(v)) for k, v in {**A.PLANT_NAMES, **K.MORE}.items()}
    rows = csv.DictReader((l for l in (ROOT / "plants/plants-proposed.tsv").read_text(encoding="utf-8", errors="replace").splitlines() if not l.startswith("#")), delimiter="\t")
    g = {}
    for q in rows:
        if who in q["by"]:
            g.setdefault(q["drawing"].split(".")[0], set()).update(names_of(q["plant"], T, N))
    first = {}
    for l in T.copy("ZL"):
        first.setdefault(l["page"], l["w"])
    return [(p, first[p], tuple(sorted(n))) for p, n in g.items() if n and p in first and p not in ("f100r",)]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    r, rows = random.Random(21), []
    with mp.Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 20) as pool:
        def put(*q):
            rows.append(q)
            print(*q, sep=" | ", flush=True)
        for label, who in (("every guess", ""), ("Edith Sherwood's guesses", "Sherwood")):
            R = pages(who)
            print(len(R), "pages", st.mean(len(n) for _, _, n in R), "names a page", R[:4], flush=True)
            for share, part in ((1 / 4, "a quarter"), (1 / 6, "a sixth"), (1 / 10, "a tenth")):
                G = []
                for _ in range(3):
                    code = dict(zip(ABC, r.sample([chr(200 + i) for i in range(40)], len(ABC))))
                    good = set(r.sample(range(len(R)), round(share * len(R))))
                    P = []
                    for i, (_, _, n) in enumerate(R):
                        true = r.choice(n if i in good else r.choice([x[2] for x in R if x[2] != n]))
                        P.append(([tuple(code.get(c, "?") for c in true)], n))
                    G.append(K.trial(pool, P, r, 19, 4))
                put(f"Made-up pages, {label}, {part} of them right", len(R), *(round(st.mean(g[k] for g in G), 3) for k in (0, 1)), f"{sum(g[2] for g in G)} of 57", f"{sum(g[3] for g in G)} of {3 * len(R)}")
            strip = lambda w: w[1:] if w[0] in "ptkf" and len(w) > 4 else w
            for way, f in (("the first word", lambda w: w[:1]), ("the first word, its tall first letter left off", lambda w: [strip(w[0])]), ("the first or the second word", lambda w: w[:2])):
                g = K.trial(pool, [([K.split(w) for w in f(ws)], n) for _, ws, n in R], r, 59, 4)
                put(f"The Voynich, {label}, {way}", len(R), round(g[0], 3), round(g[1], 3), f"{g[2]} of 59", f"{g[3]} of {len(R)}")
    with open(ROOT / "meaning/plant-names-all.tsv", "w", encoding="utf-8", newline="\n") as o:
        o.write("# written by tools/plant-names-all.py\ntext\tpages\tfit\tfit with the plants on the wrong pages\twrong pages that fit as well\tnew pages read right\n")
        for q in rows:
            o.write("\t".join(map(str, q)) + "\n")


if __name__ == "__main__":
    main()
