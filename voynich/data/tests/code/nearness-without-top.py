"""Do neighboring paragraphs share a wide set of words, or a few favorites? Every text of copy-or-subject.py with its top words taken out.

    python -X utf8 voynich/tools/nearness-without-top.py FOLDER          FOLDER as in texts_all.py; writes meaning/nearness-without-top.tsv

Nearness: how many times as often the same word of four letters or more comes back in the next paragraph as in pages five or more apart. Again
without the 5, 10 and 20 words that add the most to it in that text, and the lowest it goes with any one page left out. Star, bath and plant
pages of the Voynich and 21 fakes, and the cookbooks.
"""
import importlib, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
SW = importlib.import_module("shared-star-words")
C, ROOT = SW.C, SW.ROOT


def measure(P):
    def lift(q):
        return (sum(q[0].values()) / q[2]) / (sum(q[1].values()) / q[3])
    q = SW.near_far(P)
    ex = {w: q[0][w] - q[1][w] * q[2] / q[3] for w in q[0]}
    top = sorted(ex, key=lambda w: -ex[w])
    return [lift(q)] + [lift(SW.near_far(P, frozenset(top[:k]))) for k in (5, 10, 20)] + [min(lift(SW.near_far(P[:i] + [[]] + P[i + 1:])) for i in range(len(P)) if len(P[i]) > 1)]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = []
    for name, pages in C.texts().items():
        P = C.paragraphs(pages, name.startswith("cookbook"))
        if sum(max(0, len(p) - 1) for p in P) < 40 or len(P) < 12:
            continue
        rows.append((name, *measure(P)))
    (ROOT / "meaning/nearness-without-top.tsv").write_text("# written by tools/nearness-without-top.py\ntext\tall_words\tless_5\tless_10\tless_20\tlowest_page_out\n" + "\n".join("\t".join([q[0]] + [f"{x:.2f}" for x in q[1:]]) for q in rows) + "\n", encoding="utf-8", newline="\n")
    for where in ("star pages", "without page 58", "bath", "plant"):
        print(where)
        for q in rows:
            if "Voynich" in q[0] and where in q[0] and (where != "star pages" or "58" not in q[0]):
                print("  ", q[0], " ".join(f"{x:.2f}" for x in q[1:]))
        F = [q for q in rows if "fake" in q[0] and where in q[0] and (where != "star pages" or "58" not in q[0])]
        for i, k in enumerate(("all", "-5", "-10", "-20", "page out")):
            print("   fakes", k, " ".join(f"{x:.2f}" for x in sorted((q[i + 1] for q in F), reverse=True)))
    K = [q for q in rows if q[0].startswith("cookbook")]
    for i, k in enumerate(("all", "-5", "-10", "-20", "page out")):
        print("cookbooks", k, " ".join(f"{x:.2f}" for x in sorted(q[i + 1] for q in K)))


if __name__ == "__main__":
    main()
