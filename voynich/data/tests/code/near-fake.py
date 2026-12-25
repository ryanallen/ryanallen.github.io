"""Can a fake with no meaning share words between neighboring star paragraphs as much as the Voynich, and still get the rest right?

    python -X utf8 voynich/tools/near-fake.py FOLDER DIR PYTHON     arguments as in drift-tune.py; writes meaning/near-fake.tsv

My fake maker at its best settings (meaning/drift-winner.json) with one more habit: on the star pages the writer takes this share of the words
whole from the last paragraph on the page. Eight books for each share. Nearness as in nearness-without-top.py, near misses for each same word as
in copy-or-subject.py, and the miss on the 27 rules of drift-tune.py, odd and even leaves (1 is a miss of about one step on each rule).
"""
import collections, concurrent.futures as cf, csv, importlib, json, pathlib, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
D = importlib.import_module("drift-tune")
NW = importlib.import_module("nearness-without-top")
C, ROOT = NW.C, NW.ROOT
SHARES, N = (0, .05, .1, .15, .2, .3), 8


def star():
    with open(ROOT / "pages/holdout.tsv", encoding="utf-8") as f:
        return {q["page"] for q in csv.DictReader((l for l in f if l[0] != "#"), delimiter="\t") if q["section"] == "S" and q["set"] == "development"}


def near(path):
    want, G, k = star(), collections.OrderedDict(), 0
    for t in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"<([^.>]+)\.[^>]*>\s*(.*)", t)
        if m and m[1] in want:
            k += "<%>" in m[2]
            w = [x for x in re.sub(r"<[^>]*>", ".", m[2]).replace("{", "").replace("}", "").split(".") if x]
            if w:
                G.setdefault(m[1], []).append((w, k, 0))
    P = C.paragraphs(list(G.values()), False)
    return NW.measure(P)[:4] + [C.ratio(*C.rates(P), range(len(P)))[2]]


def one(path):
    return near(path), [D.measure((path, odd)) for odd in (1, 0)]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    (D.DIR / "text").mkdir(parents=True, exist_ok=True)
    win = json.loads((ROOT / "meaning/drift-winner.json").read_text(encoding="utf-8"))
    D.write([{**D.job(f"near{int(1000 * s)}_{b}", 300000 + b, win), "para": s, "para_from": 103} for s in SHARES for b in range(N)])
    rows = []
    with cf.ProcessPoolExecutor(10) as ex:
        n, real = ex.submit(one, D.QUIM / "real.txt").result()
        rows.append(("The Voynich", 1, *(f"{x:.2f}" for x in n), "", ""))
        for s in SHARES:
            R = list(ex.map(one, [D.DIR / f"text/near{int(1000 * s)}_{b}.txt" for b in range(N)]))
            cols = [[r[0][i] for r in R] for i in range(5)] + [[D.loss(r[1][o], real[o]) for r in R] for o in (0, 1)]
            rows.append((f"My fakes, {s:.0%} of words from the last paragraph", N, *(f"{st.mean(c):.2f} ({min(c):.2f} to {max(c):.2f})" for c in cols)))
    (ROOT / "meaning/near-fake.tsv").write_text("# written by tools/near-fake.py\ntext\tbooks\tall_words\tless_5\tless_10\tless_20\tone_off_per_same\tmiss_odd\tmiss_even\n" + "\n".join("\t".join(map(str, q)) for q in rows) + "\n", encoding="utf-8", newline="\n")
    for q in rows:
        print(*q, sep=" | ")


if __name__ == "__main__":
    main()
