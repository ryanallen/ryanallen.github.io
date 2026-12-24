"""Does a word that starts with sh draw a q word because of the sh, or because of a few common words?

    python voynich/tools/sh-or-word.py

Every pair of words that differ only in starting with sh or with ch (shedy and chedy, shol and chol), where each stands before another word in
its line at least 10 times: how often the next word starts with q after each. If the pull belongs to the sign, the sh word wins in most pairs,
common or rare; if it belongs to a few words, it wins about half the time. For the Voynich in two typed copies and our five fakes, on the working
pages written each way. Writes meaning/sh-or-word.tsv, a row for each pair and a row that sums each book up.
"""
import collections, importlib, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
SC = importlib.import_module("parts-sort-scribes")
T = SC.T
EVA = {v: k for k, v in importlib.import_module("parts-sort").F.CUR.items()}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    books = {"Voynich": SC.voynich("ZL"), "Voynich, second typed copy": SC.voynich("IT")}
    for f in sorted((grid.ROOT / "sources/controls/hidden/hid2").glob("my fake ?.txt")):
        books[f.stem] = SC.named(f)
    rows = [("book", "pages", "the rest of the word", "times the sh word stands before a word", "a q word follows the sh word (%)", "times the ch word does", "a q word follows the ch word (%)", "sh wins")]
    for name, g in books.items():
        for way, said in (("B", "second way"), ("A", "first way")):
            n = collections.defaultdict(lambda: [0, 0])
            for p in g:
                if p in T.DEV and T.CUR[p] == way:
                    for l in g[p]:
                        for a, b in zip(l, l[1:]):
                            n[tuple(a)][b[0] == "4"] += 1
            pairs = sorted(((w[1:], n[w], n[("S",) + w[1:]]) for w in list(n) if w[0] == "Z" and sum(n[w]) >= 10 and sum(n[("S",) + w[1:]]) >= 10), key=lambda q: -sum(q[1]))
            wins = sum(s[1] / sum(s) > c[1] / sum(c) for _, s, c in pairs)
            ties = sum(s[1] / sum(s) == c[1] / sum(c) for _, s, c in pairs)
            k, m = wins, len(pairs) - ties
            luck = sum(math.comb(m, i) for i in range(k, m + 1)) / 2 ** m if m else 1
            S, C = [sum(s[i] for _, s, c in pairs) for i in (0, 1)], [sum(c[i] for _, s, c in pairs) for i in (0, 1)]
            rows.append((name, said, f"all {len(pairs)} pairs: sh wins {wins}, ties {ties}, odds of that many wins by luck {luck:.4f}", str(sum(S)), f"{100 * S[1] / max(1, sum(S)):.1f}", str(sum(C)), f"{100 * C[1] / max(1, sum(C)):.1f}", ""))
            print(*rows[-1], sep="\t")
            for rest, s, c in pairs:
                rows.append((name, said, "".join(EVA.get(x, x) for x in rest), str(sum(s)), f"{100 * s[1] / sum(s):.1f}", str(sum(c)), f"{100 * c[1] / sum(c):.1f}", "yes" if s[1] / sum(s) > c[1] / sum(c) else "no"))
    (grid.ROOT / "meaning/sh-or-word.tsv").write_text("# written by tools/sh-or-word.py\n" + "\n".join("\t".join(q) for q in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
