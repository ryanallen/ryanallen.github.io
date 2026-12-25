"""Can the first 20 words pick their own last 20? Run with --controls before --all."""
import collections
import csv
import html
import pathlib
import random
import re
import statistics
import sys
import unicodedata

import grid

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCES = ROOT / "sources"
N = 20


def words(s):
    s = unicodedata.normalize("NFD", html.unescape(s).lower())
    return re.findall(r"[^\W\d_]+", "".join(x for x in s if not unicodedata.combining(x)))


def herbals():
    latin = SOURCES / "controls/alchemical-herbal-ponzi.src"
    chapters = []
    for line in latin.read_text(encoding="utf8").splitlines():
        if line.startswith("@section 2 "):
            chapters.append([])
        elif chapters and line.startswith("  "):
            chapters[-1].extend(words(re.sub(r"\{.*?\}", " ", line)))
    yield "Latin plant book", chapters
    german = SOURCES / "gaskell-bowern/data/texts/meaningful/texts/Historical - German - Technical - German Herbarium.txt"
    text = german.read_text(encoding="utf8")
    heads = [m.start() for m in re.finditer(r"(?im)^(?:.{1,36} )?(?:erst|fünfft|[ivx]+) ca(?:p(?:i\w*)?)?\.? *$", text)
             if not re.match(r"(in |dem |capit|b.ch|sp)", text[m.start():])]
    assert len(heads) == 28, "Check the German chapter headings"
    yield "German plant book", [words(text[a:b]) for a, b in zip(heads, heads[1:] + [len(text)])]


def plants():
    working = {r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"] == "development"}
    return {r["page"]: r["currier"] for r in grid.read_tsv(ROOT / "pages/text-pages.tsv")
            if r["page"] in working and r["illustration"] == "H" and r["currier"] in ("A", "B")}


def groups(name, pages, styles):
    for style, label in (("A", "first spelling style"), ("B", "second spelling style")):
        yield name + ", " + label, [pages[p] for p, v in styles.items() if v == style and p in pages]


def fakes(styles):
    folder = SOURCES / "controls"
    books = [(f"Quim Quadrada {i}", folder / f"quimqu-skribe/repo/scribe/manuscript_out/scribe_seed{i}.txt")
             for i in range(1, 6)]
    books += [(f"My fake {i + 1}", folder / f"web-fakes/web_{i}.txt") for i in range(16)]
    for name, path in books:
        pages = collections.defaultdict(list)
        for line in path.read_text(encoding="utf8").splitlines():
            m = re.match(r"<([^.>]+)\.[^,>]+,.P[^>]*>\s*(.*)", line)
            if m and m[1] in styles:
                pages[m[1]].extend(grid.words_of(grid.clean(m[2]), False))
        yield from groups(name, pages, styles)


def manuscript(styles, split):
    pages = {}
    for page in styles:
        text = (grid.TEXT / (page + ".txt")).read_text(encoding="utf8")
        pages[page] = [w for line in grid.read_page(page, text, {}) if line["unit"] == "P"
                       and not line["sequence"] for w in grid.words_of(line["body"], split)]
    yield from groups("Voynich, " + ("split at doubtful spaces" if split else "sure spaces only"), pages, styles)


def score(pairs):
    """Compare every opening to every wrong ending in its group. A tie earns half."""
    index = collections.defaultdict(list)
    for j, (_, end) in enumerate(pairs):
        for word in set(end):
            index[word].append(j)
    n = len(pairs)
    assert n > 1
    points = 0
    for i, (start, _) in enumerate(pairs):
        overlap = [0] * n
        for word in set(start):
            for j in index[word]:
                overlap[j] += 1
        own = overlap[i]
        points += sum(x < own for x in overlap) + (overlap.count(own) - 1) / 2
    return 100 * points / (n * (n - 1))


def mixed(pairs, rng):
    result = [(a.copy(), b.copy()) for a, b in pairs]
    picks = [(part, i) for pair in result for part in pair for i in rng.sample(range(N), N // 2)]
    pool = [part[i] for part, i in picks]
    rng.shuffle(pool)
    for (part, i), value in zip(picks, pool):
        part[i] = value
    return result


def trials(name, chapters):
    pairs = [(c[:N], c[-N:]) for c in chapters if len(c) >= N * 2]
    rng = random.Random("third " + name)
    for _ in range(100):
        trial = []
        for a, b in pairs:
            end = b.copy()
            if rng.randrange(3) == 0:
                end[rng.randrange(N)] = rng.choice(a)
            trial.append((a, end))
        yield score(trial)


def sparse(name, chapters):
    return f"{statistics.mean(trials(name, chapters)):.1f}"


def gaps():
    with (ROOT / "meaning/plant-endings.tsv").open(encoding="utf8") as stream:
        old = {row["text"]: row for row in csv.DictReader(stream, delimiter="\t")}
    rows = []
    books = iter(fakes(plants()))
    for first, a in books:
        second, b = next(books)
        name = first.split(",")[0]
        assert first == name + ", first spelling style" and second == name + ", second spelling style"
        x, y = list(trials(first, a)), list(trials(second, b))
        for key, values in [(first, x), (second, y)]:
            assert f"{statistics.mean(values):.1f}" == old[key]["third"]
        diff = [i-j for i, j in zip(x, y)]
        assert len(diff) == 100
        fixed = score([(c[:N], c[-N:]) for c in b if len(c) >= 2*N])
        assert f"{fixed:.1f}" == old[second]["original"]
        hits = [(j, i) for j, i in enumerate(x, 1) if i >= 65.9 and fixed <= 54]
        example = f"{hits[0][0]} ({hits[0][1]:.1f}%, {fixed:.1f}%)" if hits else ""
        rows.append([name] + [f"{float(old[first][k])-float(old[second][k]):.1f}"
                              for k in ("original", "third")] +
                    [sum(d >= 11.9 for d in diff), sum(abs(d) >= 11.9 for d in diff),
                     sum(i >= 65.9 and j <= 54 for i, j in zip(x, y)),
                     sum(i-fixed >= 11.9 for i in x), len(hits), example])
    assert len(rows) == 21
    with (ROOT / "meaning/plant-gaps.tsv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow("text before after lead either both firstLead firstBoth example".split())
        writer.writerows(rows)
    print("Lead, either way, both scores, first group only lead and both:", *[sum(v) for v in list(zip(*rows))[3:-1]])


def run(name, chapters):
    pairs = [(c[:N], c[-N:]) for c in chapters if len(c) >= N * 2]
    rng = random.Random(name)
    shuffled = [score(mixed(pairs, rng)) for _ in range(100)]
    copied = []
    for _ in range(100):
        trial = []
        for a, b in pairs:
            end = b.copy()
            end[rng.randrange(N)] = rng.choice(a)
            trial.append((a, end))
        copied.append(score(trial))
    return [name, len(pairs)] + [f"{x:.1f}" for x in (score(pairs), statistics.mean(shuffled),
                                min(shuffled), max(shuffled), statistics.mean(copied))]


def check():
    assert score([(["a"], ["a"]), (["b"], ["b"])]) == 100
    assert score([(["a"], ["b"]), (["b"], ["a"])]) == 0
    assert score([(["a"], ["a"]), (["a"], ["a"])]) == 50
    pairs = [(list(range(N)), list(range(N, 2*N)))]
    a, b = mixed(pairs, random.Random(9))[0]
    assert sorted(a + b) == list(range(2*N))
    assert pairs[0][0] == list(range(N))


if __name__ == "__main__":
    check()
    if sys.argv[1:] == ["--gaps"]:
        gaps()
        sys.exit()
    if sys.argv[1:] == ["--third"]:
        out = ROOT / "meaning/plant-endings.tsv"
        rows = list(csv.reader(out.read_text(encoding="utf8").splitlines(), delimiter="\t"))
        assert rows[0][-1] == "copied"
        extra = {name: sparse(name, group) for name, group in fakes(plants())}
        with out.open("w", encoding="utf8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
            writer.writerow(rows[0] + ["third"])
            for row in rows[1:]:
                writer.writerow(row + [extra.get(row[0], "")])
        sys.exit()
    if sys.argv[1:] not in (["--controls"], ["--all"]):
        sys.exit("Use --controls, --all or --gaps")
    styles = plants()
    rows = [run(*book) for book in herbals()]
    rows.extend(run(*book) for book in fakes(styles))
    if "--all" in sys.argv:
        rows = [run(*book) for split in (False, True) for book in manuscript(styles, split)] + rows
        with (ROOT / "meaning/plant-endings.tsv").open("w", encoding="utf8", newline="") as out:
            writer = csv.writer(out, delimiter="\t", lineterminator="\n")
            extra = {name: sparse(name, group) for name, group in fakes(styles)}
            writer.writerow("text pages original mixed low high copied third".split())
            writer.writerows(row + [extra.get(row[0], "")] for row in rows)
    for row in rows:
        print(*row)
