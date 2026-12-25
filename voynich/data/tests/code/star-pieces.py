"""Compare equal passages from star paragraphs, artificial writing and German prose.

    python tools/star-pieces.py sources/corpora
"""
import csv
import importlib
import random
import statistics

prose = importlib.import_module("prose-lines")
order = prose.order
usual = prose.omit.usual


def collect():
    for name, raw in order.star_texts():
        groups = []
        for page in raw:
            words = [[w for line in p for w in line] for p in order.paragraphs(page)]
            groups.append([w for w in words if len(w) >= 36])
        yield name, groups
    text = [w for w in prose.paragraphs() if len(w) >= 36]
    yield "Kafka, The Trial", [text[i:i+8] for i in range(0, len(text), 8)]


def main():
    rows = []
    for name, groups in collect():
        size = sum(map(len, groups))
        rng = random.Random(name)
        for label in ("Start", "After one word", "Inside", "End"):
            scores = []
            for trial in range(20 if label == "Inside" else 1):
                pages = []
                for page in groups:
                    paras = []
                    for words in page:
                        at = {"Start": 0, "After one word": 1, "End": len(words)-18}.get(label)
                        if at is None:
                            at = rng.randrange(1, len(words)-18)
                        paras.append(prose.fit(words[at:at+18], [6, 6, 6]))
                    pages.append(paras)
                (pairs, hits), draw = usual.prepare(pages)
                assert (pairs, hits) == order.scores(order.count(pages))[::2]
                mixes = [100*v/k for k, v in (draw(rng, False) for _ in range(50)) if k]
                assert len(mixes) == 50
                scores.append(100*hits/pairs)
                rows.append([name, size, label, trial+1, pairs, hits, f"{scores[-1]:.3f}",
                             f"{min(mixes):.3f}", f"{statistics.mean(mixes):.3f}", f"{max(mixes):.3f}"])
            print(name, size, label, round(statistics.median(scores), 3), flush=True)
    with (order.grid.ROOT / "meaning/star-pieces.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow("text paragraphs part attempt pairs points percent low mean high".split())
        writer.writerows(rows)


if __name__ == "__main__":
    main()
