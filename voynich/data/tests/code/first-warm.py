"""Check invented paragraph openings on the four kinds of page the button offers."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

long = importlib.import_module("first-long")
kinds = {"Plants": "1 herbal", "Baths": "2 biological", "Stars": "3 stars", "Jars": "1 pharmaceutical"}


def display_code(code):
    # Keep the counter global and make a fresh writer for each displayed page.
    start = code.index("const w = new Writer")
    stop = code.index("const lines=T.pages")
    inner = code[start:stop].replace("let changes = 0;", "")
    return code[:start] + """
let changes = 0;
const lines = [];
for (let index = 2; index < T.pages.length; index++) {
""" + inner.replace("new Writer(T,seed)", "new Writer(T,seed+index)") + """
  w.below(T.pages.length-2);
  w.page(index-2);
  w.page(index-1);
  lines.push(...w.page(index).map(l=>l.ws));
}
process.stdout.write(JSON.stringify({changes,lines}));
"""


def subset(tables, kind, real, starts):
    take = [i for i, p in enumerate(tables["pages"]) if p[3]+" "+p[4] == kinds[kind] and len(tables["lines"][i]) >= 6]
    pages = [tables["pages"][i] for i in take]
    lines = [tables["lines"][i] for i in take]
    use = {p[0] for p in pages[2:]}
    return dict(tables, pages=pages, lines=lines), {k:w for k,w in real.items() if k[0] in use}, {k for k in starts if k[0] in use}


def generate(tables, seed, rule, real, code):
    import json
    import subprocess
    payload = json.dumps(dict(T=tables, seed=seed, rule=rule))
    run = subprocess.run(["node", "--no-warnings", "--input-type=module", "-e", code], cwd=grid.ROOT,
                         input=payload, text=True, encoding="utf8", stdout=subprocess.PIPE, check=True)
    result = json.loads(run.stdout)
    lines = iter(result["lines"])
    words = {}
    for page, layout in zip(tables["pages"][2:], tables["lines"][2:], strict=True):
        for n, _, _, _, l in layout:
            ws = next(lines)
            assert n == len(ws)
            for i, w in enumerate(ws):
                k = page[0], l, i
                if k in real:
                    assert w.isalpha()
                    words[k] = w
    assert next(lines, None) is None and words.keys() == real.keys()
    return words


def measure(words, starts):
    other = [long.unused.shape(w)[1] for k, w in words.items() if not k[2] and k not in starts]
    from collections import Counter, defaultdict
    counts = Counter(words.values())
    pages = defaultdict(set)
    for k, w in words.items():
        pages[k[0]].add(w)
    local = 100 * (1 - sum(map(len, pages.values())) / len(words))
    size = np.array([long.unused.shape(words[k])[1] for k in sorted(starts)])
    plain = [counts[w]==1 for k, w in words.items() if not k[2] and k not in starts]
    return [len(starts), size.mean(), 100*np.mean(size>=7), sum(counts[words[k]]==1 for k in starts),
            long.again.count(starts, words), 100*np.mean(plain), len(counts), local, np.mean(other)]


def rows():
    tables, real, starts = long.layout()
    code = display_code(long.node)
    with ThreadPoolExecutor(3) as pool:
        for index, kind in enumerate(kinds):
            t, w, s = subset(tables, kind, real, starts)
            yield [kind, "Book", "-", len(t["pages"])-2, *measure(w, s)]

            def trial(pair):
                seed, rule = pair
                out = generate(t, seed, rule, w, code)
                return [kind, rule, seed, len(t["pages"])-2, *measure(out, s)]

            for row in pool.map(trial, [(543000+index*10000+i*100, rule)
                                        for i in range(8) for rule in ("Usual", "Coin", "Longer")]):
                yield row
            print(kind, "done", flush=True)


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT / "meaning/first-warm.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("kind rule seed pages starts length long once again other types local line".split())
        for row in data:
            wr.writerow([round(float(v), 5) if isinstance(v, float) else v for v in row])
    for kind in kinds:
        for rule in ("Book", "Usual", "Coin", "Longer"):
            nums = np.array([row[4:] for row in data if row[:2] == [kind, rule]])
            print(kind, rule, nums.mean(axis=0).round(3))
