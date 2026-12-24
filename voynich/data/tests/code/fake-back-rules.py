"""Does fitting words to the last two signs before them help or hurt our fake on the rules it was tuned on?

    python voynich/tools/fake-back-rules.py DIR      DIR: fakes written by drift-write.py, "plain N.txt" (back=0) and "back N.txt" (back=1), same seeds

The 27 rules and the score of drift-tune.py (lower is closer to the Voynich; a step is about how much two fakes with the same settings differ),
for each fake on the odd leaves, which the settings were tuned on, and on the even leaves. Writes meaning/fake-back-rules.tsv.
"""
import concurrent.futures as cf, importlib, pathlib, sys
here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import grid
DIR = pathlib.Path(sys.argv[1]).resolve()
sys.argv = ["drift-tune.py", "", str(DIR / "tune"), sys.executable, "0"]  # drift-tune reads its folders from the command line
D = importlib.import_module("drift-tune")


def main():
    books = sorted(DIR.glob("* ?.txt"))
    with cf.ProcessPoolExecutor(10) as ex:
        real = {odd: ex.submit(D.measure, (D.QUIM / "real.txt", odd)).result() for odd in (1, 0)}
        jobs = [(b, odd) for b in books for odd in (1, 0)]
        M = dict(zip(jobs, ex.map(D.measure, jobs)))
    rows = [("fake", "two_signs_back", "leaves", "score", *D.STEP)]
    for odd in (1, 0):
        rows.append(("the Voynich", "", "odd" if odd else "even", "", *(f"{real[odd][k]:.3f}" for k in D.STEP)))
        for b in books:
            rows.append((b.stem, "yes" if b.stem.startswith("back") else "no", "odd" if odd else "even", f"{D.loss(M[b, odd], real[odd]):.2f}", *(f"{M[b, odd][k]:.3f}" for k in D.STEP)))
    (grid.ROOT / "meaning/fake-back-rules.tsv").write_text("# written by tools/fake-back-rules.py\n" + "\n".join("\t".join(q) for q in rows) + "\n", encoding="utf-8", newline="\n")
    for q in rows:
        print(*q[:4], sep="\t")


if __name__ == "__main__":
    main()
