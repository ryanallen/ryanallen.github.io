"""Does the Voynich have a code whose table changes every few pages, or one with a lot of junk?

    python voynich/tools/stretch-code.py FOLDER     FOLDER as in texts_all.py
    python voynich/tools/stretch-code.py --self-test

A changed table hides from code-or-fake.py, because the whole book is added up. Here each stretch of 1, 2, 4, 8 or 16 pages is taken alone: how many times
the same two words, in the same order, come back inside it. That is set against 60 new orders of the book's own lines that keep all seven rules of
what-is-left.py. more: the extra repeats, as a share of what the orders have. spreads: how many spreads of the orders the real one sits above them.
Codes with a table for every 1, 2, 4, 8 pages and half or no junk are made by code-or-fake.py. Development pages only. Writes meaning/stretch-code.tsv.
"""
import collections, concurrent.futures as cf, importlib, pathlib, random, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT = pathlib.Path(__file__).resolve().parents[1]
K, C = importlib.import_module("what-is-left"), importlib.import_module("code-or-fake")
SIZES = (1, 2, 4, 8, 16)


def back(L, page):
    out = []
    for size in SIZES:
        c = collections.Counter((p // size, a, b) for l, p in zip(L, page) for a, b in zip(l, l[1:]))
        out.append(sum(v * (v - 1) // 2 for v in c.values()))
    return out


def one(job):
    name, kind, P = job
    P = [[l for l in p if len(l) > 3] for p in P]
    page, L = [i for i, p in enumerate(P) for _ in p], [l for p in P for l in p]
    Z = np.array([back(o, page) for o in K.orders(L, K.SETS[-1], random.Random(1))], float)
    R = np.array(back(L, page), float)
    return name, kind, [(int(r), float(r / m - 1), float((r - m) / s)) for r, m, s in zip(R, Z.mean(0), Z.std(0))]


def main():
    P, B = T.pages(T.copy("ZL")), T.bible(sys.argv[1])
    J = [(f"Voynich {c}", "Voynich", T.pages(T.copy(c))) for c in ("ZL", "IT", "RF")]
    M, S = importlib.import_module("middles"), importlib.import_module("same-company")
    J += [(f"quimqu fake {i + 1}", "fake", list(M.fake(k).values())) for i, k in enumerate(M.FAKES)]
    J += [(f"my fake {f.stem.split()[-1]}", "our fake", [p for Q in S.coded(f).values() for p in Q]) for f in sorted((ROOT / "sources/controls/hidden/back-full").glob("full*.txt"))]
    for k in ("German", "Latin"):
        s = [c for p in B["Bible, " + k] for l in p for w in l for c in T.norm(w)][:60000]
        for every in (1, 2, 4, 8, 0):
            for junk in (0, .5):
                for seed in range(2):
                    J.append((f"{k}, new table every {every} pages" * bool(every) + f"{k}, one table" * (not every) + ", half junk" * bool(junk), "code", C.code(P, s, random.Random(f"{k}{seed}{every}"), junk, every)))
    with cf.ProcessPoolExecutor(8) as ex:
        R = list(ex.map(one, J))
    rows = ["text\tkind\tpages_in_a_stretch\tpairs_that_came_back\tmore\tspreads"]
    for n, k, v in R:
        rows += [f"{n}\t{k}\t{s}\t{a}\t{b:.3f}\t{c:.1f}" for s, (a, b, c) in zip(SIZES, v)]
        print(n.ljust(48), " ".join(f"{b:+.2f}/{c:.1f}".rjust(11) for _, b, c in v))
    (ROOT / "meaning/stretch-code.tsv").write_text("# written by tools/stretch-code.py\n" + "\n".join(rows) + "\n", encoding="utf-8", newline="\n")


def self_test():
    assert back([["a", "b", "a", "b"], ["a", "b"]], [0, 1]) == [1, 3, 3, 3, 3]
    print("self-test: 1 of 1")


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main()
