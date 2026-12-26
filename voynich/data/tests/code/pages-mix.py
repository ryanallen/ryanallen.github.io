"""Choose a source frequency on one plant hand before testing the others."""
import csv
import importlib
import numpy as np
import grid

fill = importlib.import_module("pages-fill")
N = 500
rules = ["Sheet", "Face", "Page", "Paragraph", "Every 35"]
names = ["Plant 1", "Plant 2", "Baths", "Stars"]


def groups():
    meta, words = fill.paras.faces.src.sample()
    sizes = {p: list(map(len, ps)) for _, pages, _, all_ps in fill.paras.book()
             for p, ps in zip(pages, all_ps)}
    ids = {}
    codes = {p: np.array([ids.setdefault(w, len(ids)) for w in ws]) for p, ws in words.items()}
    sets = {k: [] for k in names}
    for sheet, g, pages, _ in fill.paras.faces.sample():
        key = meta[pages[0]][:3]
        assert all(meta[p][:3] == key and sum(sizes[p]) == len(words[p]) for p in pages)
        donors = [codes[p] for p in sorted(meta) if meta[p][:3] == key
                  and p[:-1] not in {q[:-1] for q in pages}]
        if not donors:
            assert sheet == "F1"
            continue
        name = {"B": "Baths", "S": "Stars", "H": "Plant " + key[0]}[g]
        sets[name].append(([sizes[p] for p in pages], [codes[p][None, :] for p in pages],
                           np.concatenate(donors), np.cumsum([0]+list(map(len, donors)))))
    assert list(map(len, sets.values())) == [15, 5, 4, 2]
    return sets, len(ids)


def choices(lengths, rule, pool, edges, rng):
    def choose(n):
        position = rng.integers(len(pool), size=(N, n))
        return np.searchsorted(edges, position, side="right") - 1
    if rule == "Sheet":
        sources = [choose(1)] * 4
    elif rule == "Face":
        outer, inner = choose(1), choose(1)
        sources = [outer, inner, inner, outer]
    elif rule == "Page":
        sources = [choose(1) for _ in lengths]
    elif rule == "Paragraph":
        sources = [np.repeat(choose(len(ps)), ps, axis=1) for ps in lengths]
    else:
        assert rule == "Every 35"
        sources = [np.repeat(choose((sum(ps)+34)//35), 35, axis=1)[:, :sum(ps)] for ps in lengths]
    for ps, s in zip(lengths, sources):
        size = (N, sum(ps))
        yield (pool[rng.integers(edges[s], edges[s+1], size=size)],
               rng.choice(pool, size), rng.integers(10, size=size))


def fit(data, width):
    rng = np.random.default_rng(500)
    goal = np.mean([fill.scores(ws, width)[0, 2] for _, ws, _, _ in data])
    result = {}
    for rule in rules:
        repeats = np.zeros(11)
        for lengths, _, pool, edges in data:
            for local, common, roll in choices(lengths, rule, pool, edges, rng):
                for j in range(11):
                    x = fill.profile(np.where(roll < j, local, common), width)
                    repeats[j] += fill.K - x.sum()/N
        repeats /= 4*len(data)
        result[rule] = int(np.argmin(abs(repeats-goal)))
        print(rule, result[rule], repeats.round(3), flush=True)
    return result



def rows():
    sets, width = groups()
    settings = fit(sets[names[0]], width)
    rng = np.random.default_rng(5001)
    for name, group in sets.items():
        for rule in ["Book", "Pool"] + rules:
            j = settings.get(rule, 0)
            pages = []
            for lengths, ws, pool, edges in group:
                if rule == "Book":
                    x = ws
                elif rule == "Pool":
                    x = [rng.choice(pool, (N, sum(ps))) for ps in lengths]
                else:
                    x = [np.where(roll < j, local, common)
                         for local, common, roll in choices(lengths, rule, pool, edges, rng)]
                pages.append(fill.scores(x, width))
            values = np.mean(pages, axis=0)
            row = [name, rule, j*10 if rule != "Book" else "-", len(group), len(values)]
            for i in (2, 0, 1):
                v = values[:, i]
                row.extend(round(float(z), 5) for z in (v.mean(), *np.quantile(v, [.025, .975])))
            yield row


def check():
    pool, edges = np.arange(6), np.array([0, 1, 6])
    rng = np.random.default_rng(15)
    for rule in rules:
        samples = list(choices([[21, 35]]*4, rule, pool, edges, rng))
        assert all(local.shape == common.shape == roll.shape == (N, 56)
                   for local, common, roll in samples)
        a, b, c, d = [local == 0 for local, _, _ in samples]
        assert np.all(a[:, :21] == a[:, :1])
        assert np.array_equal(a, b) == (rule == "Sheet")
        assert np.array_equal(a, d) == (rule in ("Face", "Sheet"))
        assert np.array_equal(b, c) == (rule in ("Face", "Sheet"))
        assert np.array_equal(a[:, 0], a[:, 21]) == (rule != "Paragraph")
        assert np.array_equal(a[:, 34], a[:, 35]) == (rule != "Every 35")
        assert abs(a.mean()-1/6) < .06


if __name__ == "__main__":
    check()
    data = list(rows())
    with (grid.ROOT/"meaning/pages-mix.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("group rule pct sheets runs repeats few many shared low high lead left right".split())
        wr.writerows(data)
    for row in data:
        print(*row[:3], *row[5::3])
