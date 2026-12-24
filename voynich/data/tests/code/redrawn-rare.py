"""Do two pages that draw the same plant share rare words? Harks's check (Voynich Ninja, thread 6427, 18 December 2026) on our own pairs.

    python voynich/tools/redrawn-rare.py

The pairs are in anchors/anchor-pairs.tsv: a small plant on a jar page that voynich.nu's page descriptions (after Petersen and Knowles) call
the same as, or like, a big plant on a plant page. Only pairs with both pages among the working pages are used. A rare word is one found on
5 working pages or fewer. For each pair: the rare words both pages have. Against that, the same jar page with each other plant page written
the same way, and the middle and the spread of those. Writes meaning/redrawn-rare.tsv.
"""
import collections, csv, importlib, pathlib, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
SC = importlib.import_module("parts-sort-scribes")
T = SC.T
EVA = {v: k for k, v in importlib.import_module("parts-sort").F.CUR.items()}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = [("typed copy", "jar page", "plant page", "how sure the pair is", "rare words on the jar page", "rare words both have", "which", "the same with every other plant page: middle", "most", "plant pages with as many or more (%)")]
    kind = {q["page"]: q["illustration"] for q in csv.DictReader(open(grid.ROOT / "pages/text-pages.tsv", encoding="utf-8"), delimiter="\t")}
    for copy, said in (("ZL", "first"), ("IT", "second")):
        g = {p: {tuple(w) for l in v for w in l} for p, v in SC.voynich(copy).items() if p in T.DEV}
        on = collections.Counter(w for p in g for w in g[p])
        rare = {p: {w for w in g[p] if on[w] <= 5} for p in g}
        pairs = {}
        for q in csv.DictReader((l for l in open(grid.ROOT / "anchors/anchor-pairs.tsv", encoding="utf-8") if l[0] != "#"), delimiter="\t"):
            if q["kind"] == "pharma-herbal" and q["pharma_page"] in g and q["herbal_page"] in g:
                pairs[q["pharma_page"], q["herbal_page"]] = q["strength"].split(",")[0]
        total, chance = 0, 0
        for (j, h), sure in sorted(pairs.items()):
            both = rare[j] & rare[h]
            others = [len(rare[j] & rare[o]) for o in g if o != h and o != j and T.CUR[o] == T.CUR[h] and kind[o] == "H"]
            total, chance = total + len(both), chance + st.mean(others)
            rows.append((said, j, h, sure, str(len(rare[j])), str(len(both)), " ".join("".join(EVA.get(c, c) for c in w) for w in sorted(both)), f"{st.median(others):.0f}", str(max(others)), f"{100 * sum(x >= len(both) for x in others) / len(others):.0f}"))
        rows.append((said, "all", f"{len(pairs)} pairs", "", "", str(total), "", f"{chance:.1f} is what the other plant pages give on average, added up", "", ""))
        print(*rows[-1], sep="\t")
    (grid.ROOT / "meaning/redrawn-rare.tsv").write_text("# written by tools/redrawn-rare.py\n" + "\n".join("\t".join(q) for q in rows) + "\n", encoding="utf-8", newline="\n")
    for q in rows[1:14]:
        print(*q, sep="\t")


if __name__ == "__main__":
    main()
