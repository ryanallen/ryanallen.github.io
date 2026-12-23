"""Medieval prayers full of made-up words, a second long made-up book and a creole language, through the tests the Voynich went through.

    python voynich/tools/half-meaning.py FOLDER     FOLDER as in texts_all.py

Dennis Stallings asked on the mailing list in October 1997 for the Voynich to be set beside pidgin, chants with nonsense words and other text that only
half means something. Here:
    Sworn Book      the strings of holy-sounding names in the prayers of the Sworn Book of Honorius (Liber juratus), Joseph Peterson's copy,
                    sources/latin-notes/magic-words/juratus.htm. Only runs of six or more single words parted by marks, less every word that is in
                    the Latin or English Bible, or has one letter. meaning/half-meaning-words.tsv lists every word kept, in order.
    Loagaeth        Dee and Kelley's Liber Loagaeth, 1583
    Aukan           a creole of Suriname built mostly on English: New Testament, Bible corpus
Its prayers come back several times, copied, so it is also run with every word left out that stands in a pair of words that already came.
Tests, all on as many words as the Sworn Book has:
    toss            share of letter pairs swapped as if by coin toss (steady-swaps.py, under 0.05), with the number of pairs it could test
    order           bits a word lost when the words are mixed up (word-order.py), on 20,000 letters
    neighbor, next  how much the letter after a vowel gives the vowel away, and bits to guess the next letter (letter-groups.py)
    different       different words among each 1,000
    twice           words that come twice in a row, in 1,000
Longer texts are cut into up to four stretches from different places and averaged. Writes meaning/half-meaning.tsv.
"""
import concurrent.futures as cf, html, importlib, pathlib, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT = T.grid.ROOT
SS, WO, LG, LC = (importlib.import_module(n) for n in ("steady-swaps", "word-order", "letter-groups", "line-code"))
flat = lambda P: [w for p in P for l in p for w in l]


def sworn(known):
    raw = (ROOT / "sources/latin-notes/magic-words/juratus.htm").read_bytes()
    t = raw.decode("utf-8", "replace")
    if t.count("\ufffd") > 50:
        t = raw.decode("cp1252", "replace")
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style).*?</\1>", " ", t))))
    out = []
    for run in re.findall(r"(?:[^\W\d_]+\s*[,.:;+✠]\s*){6,}", t):
        w = [T.norm(x) for x in re.findall(r"[^\W\d_]+", run)]
        if sum(len(x) == 1 for x in w) < len(w) / 2:
            out += [x for x in w if len(x) > 1 and x not in known]
    return out


def once(W):
    seen, drop = set(), set()
    for i, g in enumerate(zip(W, W[1:])):
        if g in seen:
            drop |= {i, i + 1}
        seen.add(g)
    return [w for i, w in enumerate(W) if i not in drop]


def score(job):
    name, kind, W, n = job
    SS.LEAST, SS.RESTS, SS.SIZE = 5, 6, 10 ** 9
    k = max(1, min(4, len(W) // n))
    rows = []
    for i in range(k):
        q = W[round(i * (len(W) - n) / max(1, k - 1)):][:n]
        s = [x[-1] for x in SS.swaps((name, kind, q))]
        m = LG.measure([list(w) for w in q])
        o = WO.order((name, kind, [[q]], 20000)) if sum(map(len, q)) + len(q) >= 20000 else None
        rows.append((len(s), 100 * sum(x < .05 for x in s) / len(s) if s else None, o[4] if o else None, m["neighbor"], m["next"],
                     st.mean(len(set(q[a:a + 1000])) for a in range(0, n - 999, 1000)), 1000 * sum(a == b for a, b in zip(q, q[1:])) / n))
    mean = lambda c: st.mean(v) if (v := [x for x in c if x is not None]) else None
    return (name, kind, k, *map(mean, zip(*rows)))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    B = T.bible(sys.argv[1])
    made = sworn(set(flat(B["Bible, Latin"])) | set(flat(B["Bible, English"])))
    (ROOT / "meaning/half-meaning-words.tsv").write_text("# written by tools/half-meaning.py\nplace\tword\n" + "".join(f"{i + 1}\t{w}\n" for i, w in enumerate(made)), encoding="utf-8", newline="\n")
    n = len(made)
    print(n, "words of the Sworn Book:", " ".join(made[:40]))
    run, grids = importlib.import_module("more-texts").loagaeth()
    deep = lambda r: [r] if isinstance(r, str) else [w for x in r for w in deep(x)]
    jobs = [("Sworn Book of Honorius, holy names", "made up by a person", made), ("Liber Loagaeth, 1583", "made up by a person", deep(run) + deep(grids))]
    for c, title in (("ZL", "Voynich"), ("IT", "Voynich, second typed copy")):
        for way, say in (("A", "first way"), ("B", "second way")):
            jobs.append((f"{title}, {say}", "Voynich", [w for w in (LC.voynich(w) for l in T.copy(c) if T.CUR[l["page"]] == way for w in l["w"]) if w.isalpha()]))
    jobs += [(name, "creole" if "Aukan" in name else "real language", flat(P)) for name, P in B.items()]
    jobs += [("German, " + name[2:], "German manuscript", flat(P)) for name, P in T.rem(sys.argv[1]).items()]
    with cf.ProcessPoolExecutor(6) as ex:
        less = once(made)
        R = list(ex.map(score, [(*j, n) for j in jobs if len(j[2]) >= n] + [("Sworn Book, repeated prayers left out", "made up by a person", less, len(less)), (jobs[1][0], *jobs[1][1:], len(jobs[1][2]))]))
    f = lambda v: "" if v is None else str(v) if isinstance(v, (str, int)) else f"{v:.2f}"
    head = ("text", "kind", "stretches", "pairs", "toss", "order", "neighbor", "next", "different", "twice")
    (ROOT / "meaning/half-meaning.tsv").write_text("# written by tools/half-meaning.py\n" + "\t".join(head) + "\n" + "".join("\t".join(map(f, q)) + "\n" for q in R), encoding="utf-8", newline="\n")
    print(*head, sep=" | ")
    for q in R:
        if q[1] not in ("real language", "German manuscript"):
            print(*map(f, q), sep=" | ")
    for kind in ("real language", "German manuscript"):
        L = [q for q in R if q[1] == kind]
        print(kind, len(L), "low middle high:", *(f"{h} " + " ".join(f(x) for x in (min(v), st.median(v), max(v))) for h, v in ((h, [q[i] for q in L if q[i] is not None]) for i, h in enumerate(head) if i > 2) if v), sep=" | ")
        print("  most toss:", sorted(((round(q[4], 1), q[0]) for q in L if q[4]), reverse=True)[:6], "least order:", sorted((round(q[5], 2), q[0]) for q in L if q[5] is not None)[:5])


if __name__ == "__main__":
    main()
