"""The one row of plant-names-all.py that stood out, run again: Edith Sherwood's guesses, the first or the second word, 299 wrong versions, three typed copies.

    python -X utf8 voynich/tools/plant-names-recheck.py [processes]          writes meaning/plant-names-recheck.tsv
"""
import importlib, multiprocessing as mp, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
K, L = importlib.import_module("plant-names-key"), importlib.import_module("plant-names-all")


def main():
    T, rows = importlib.import_module("texts_all"), []
    names = {p: n for p, _, n in L.pages("Sherwood")}
    with mp.Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 16) as pool:
        for copy in ("ZL", "IT", "RF"):
            first = {}
            for l in T.copy(copy):
                first.setdefault(l["page"], l["w"])
            P = [([K.split(w) for w in first[p][:2]], n) for p, n in names.items() if p in first]
            g = K.trial(pool, P, random.Random(5), 299, 4)
            rows.append((copy, len(P), round(g[0], 3), round(g[1], 3), f"{g[2]} of 299", f"{g[3]} of {len(P)}"))
            print(*rows[-1], sep=" | ", flush=True)
    with open(K.ROOT / "meaning/plant-names-recheck.tsv", "w", encoding="utf-8", newline="\n") as o:
        o.write("# written by tools/plant-names-recheck.py\ntext\tpages\tfit\tfit with the plants on the wrong pages\twrong pages that fit as well\tnew pages read right\n")
        for q in rows:
            o.write("\t".join(map(str, q)) + "\n")


if __name__ == "__main__":
    main()
