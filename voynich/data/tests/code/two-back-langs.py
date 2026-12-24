"""Do real languages look two letters back? The count of two-back-where.py on about a hundred Bibles and the medieval German manuscripts.

    python voynich/tools/two-back-langs.py FOLDER      FOLDER as in texts_all.py

For each text, about 12,000 words: with the last letter of a word known, how much more its last two letters tell about the first letter of the
next word, and about its first two letters, in bits a pair, less the same after words trade places on their page (10 times over; a trade keeps
every first and last letter where it was). Bibles are cut every 8 words and paged every 23 lines; the manuscripts keep their own lines.
The Voynich rows are copied from meaning/two-back-where.tsv. Writes meaning/two-back-langs.tsv.
"""
import concurrent.futures as cf, csv, importlib, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
TW = importlib.import_module("two-back-where")
PS, T = TW.PS, TW.T
WORDS, TRADES = 12000, 10


def one(job):
    kind, name, P = job
    out, n = [], 0
    for page in P:  # the first 12,000 words, whole pages
        out.append(page)
        n += sum(map(len, page))
        if n >= WORDS:
            break
    traded = [PS.traded(out, s) for s in range(TRADES)]
    got = [TW.told(out, TW.PIECES[k]) - sum(TW.told(Q, TW.PIECES[k]) for Q in traded) / TRADES for k in ("first sign", "first two signs")]
    return kind, name, str(n), *(f"{x:.4f}" for x in got)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    jobs = [("Bible", k[7:], P) for k, P in T.bible(sys.argv[1]).items()]
    jobs += [("medieval German poem" if k[0] == "V" else "medieval German, not a poem", k[2:], P) for k, P in T.rem(sys.argv[1]).items()]
    jobs = [j for j in jobs if sum(len(l) for page in j[2] for l in page) >= WORDS]
    rows = [("kind", "text", "words", "first_letter", "first_two_letters")]
    for q in csv.DictReader((l for l in open(grid.ROOT / "meaning/two-back-where.tsv", encoding="utf-8") if l[0] != "#"), delimiter="\t"):
        if q["text"].startswith("Voynich") and "all" not in q["pages"]:
            rows.append(("Voynich", f"{q['text']}, {q['pages']}", q["words"], q["first sign"], q["first two signs"]))
    with cf.ProcessPoolExecutor(8) as ex:
        for q in ex.map(one, jobs):
            rows.append(q)
            print(*q, sep="\t", flush=True)
    (grid.ROOT / "meaning/two-back-langs.tsv").write_text("# written by tools/two-back-langs.py\n" + "\n".join("\t".join(q) for q in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
