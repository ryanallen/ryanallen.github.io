"""Long and round s before m in the ReF 1.0.2 transcriptions.

Run python tools/note-s-m.py sources/corpora with ref/ReF-v1.0.2 inside
that folder. Requires numpy. Blank cells mean there is no comparison.
"""
from collections import defaultdict
import csv
from pathlib import Path
import re
import sys
import numpy as np

TOKEN = re.compile(r"<token\b[^>]*\bid=\"([^\"]+)\"[^>]*>(.*?)</token>", re.S)
DIP = re.compile(r'<tok_dipl\b[^>]*\butf="([^"]*)"')
ANN = re.compile(r'<tok_anno\b[^>]*\butf="([^"]*)"')


def spelling(s):
    a = DIP.findall(s)
    return a[0] if len(a) == 1 and a == ANN.findall(s) and a[0].isalpha() else ""


def gather(p):
    data = p.read_text(encoding="utf8")
    head = data.split("</header>", 1)[0]
    if not re.search(r"(?m)^medium: Handschrift\s*$", head) or not re.search(
            r"(?m)^time: 15,[12]\s*$", head):
        return None
    words = [(k, spelling(s)) for k, s in TOKEN.findall(data)]
    events = defaultdict(list)
    for i, (k, w) in enumerate(words):
        following = words[i+1][1] if i+1 < len(words) else ""
        for j, ch in enumerate(w):
            if ch not in "sſ" or not j or w[j-1] in "sſS":
                continue
            end = j == len(w)-1
            before = (following if end else w[j+1:]).lower().startswith("m")
            events[w[j-1].lower()].append((int(ch == "ſ"), end, before, k, w, following))
    return events


def sample(events, rng, trials):
    # Hypergeometric draws are equivalent to permuting the observed signs
    # without replacement. Each comparison uses its own marginal draws.
    counts = np.zeros((5, trials+1), dtype=int)
    n = np.zeros(5, dtype=int)
    example = ""
    for g in events.values():
        long, end, m = np.array([row[:3] for row in g], dtype=bool).T
        for j, use in enumerate((end, ~end, m & end, m & ~end, m & end)):
            n[j] += use.sum()
            counts[j, 0] += (long & use).sum()
            pool = long[m] if j == 4 else long
            if use.any():
                counts[j, 1:] += rng.hypergeometric(int(pool.sum()), int((~pool).sum()),
                                                    int(use.sum()), size=trials)
        for tall, last, before, k, w, following in g:
            if tall and last and before and not example:
                example = f"{k} {w} {following}"
    return n, counts, example


def rows(name, n, c, example=""):
    for i, label in enumerate(("At end", "Inside", "End before m", "Inside before m",
                               "Move breaks before m")):
        a = c[i, 0]
        fake = c[i, 1:]
        low, high = np.quantile(fake, [.025, .975], method="nearest")
        yield [name, label, n[i], a, n[i]-a,
               f"{100*a/n[i]:.2f}" if n[i] else "",
               low, high, int((fake <= a).sum()) if n[i] else "",
               example if i == 2 else ""]


def main():
    base = Path(sys.argv[1]) / "ref/ReF-v1.0.2"
    assert spelling('<tok_dipl utf="aſ"/><tok_anno utf="as"/>') == ""
    assert spelling('<tok_dipl utf="aſ"/><tok_anno utf="aſ"/>') == "aſ"
    rng = np.random.default_rng(503)
    trials = 1000
    total = np.zeros((5, trials+1), dtype=int)
    sizes = np.zeros(5, dtype=int)
    entries = []
    for p in sorted(path for d in ("ref-mlu", "ref-rub") for path in (base/d).glob("*.xml")):
        events = gather(p)
        if events is None:
            continue
        n, c, example = sample(events, rng, trials)
        assert np.all(c <= n[:, None]) and c[2, 0] == c[4, 0]
        total += c
        sizes += n
        entries.extend(rows(p.stem, n, c, example))
    assert entries
    summary = list(rows("All", sizes, total))
    for row in summary:
        print(row)
    print("Files", len(entries)//5, "with a long s at the end before m",
          sum(bool(r[-1]) for r in entries))
    out = Path(__file__).resolve().parents[1] / "meaning/note-s-m.tsv"
    with out.open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("file test either tall round percent low high fewer example".split())
        writer.writerows(summary + entries)


if __name__ == "__main__":
    main()
