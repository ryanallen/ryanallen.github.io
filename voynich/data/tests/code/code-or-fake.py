"""Can a real message in a code score as low as the Voynich does in what-is-left.py?

    python voynich/tools/code-or-fake.py FOLDER     FOLDER as in texts_all.py
    python voynich/tools/code-or-fake.py --self-test

Every word of the Voynich is given to one letter of the alphabet at random, so that each letter's words add up to about how common that letter is. A Bible
is then written out letter by letter, each time picking any of that letter's words, by how common it is in the Voynich and how well its first letter
suits the last letter of the word before (the Voynich's own habit). The lines are the Voynich's lines. JUNK is the share of words that stand for
nothing. new table: every page, or every leaf's worth of 4 pages, gives the words out afresh. two letters: a word stands for a pair of letters.
nothing: the same machine fed letters in random order. Scored with all seven rules of what-is-left.py kept, 5 tables each.
Development pages only. Writes meaning/code-or-fake.tsv.
"""
import collections, concurrent.futures as cf, importlib, pathlib, random, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T
ROOT = pathlib.Path(__file__).resolve().parents[1]
K = importlib.import_module("what-is-left")
RULES = K.SETS[-1]


def give(words, need, r):
    """word lists by letter: each word, commonest first within a random shake, goes to the letter still furthest short of its share."""
    tot, left, out = sum(words.values()), dict(need), collections.defaultdict(list)
    for w, c in sorted(words.items(), key=lambda x: -x[1] * r.uniform(.3, 1)):
        v = [max(0, left[k]) for k in left]
        k = r.choices(list(left), v)[0] if sum(v) > 0 else r.choice(list(left))
        out[k].append(w)
        left[k] -= c / tot
    for k in need:
        if not out[k]:
            out[k].append(r.choice(list(words)))
    return out


def code(P, text, r, junk=0, every=0):
    """P is the Voynich by pages, text a list of letters (or pairs)."""
    n = collections.Counter(w for p in P for l in p for w in l)
    e, s = collections.Counter(), collections.Counter()
    m = collections.Counter((a[-1], b[0]) for p in P for l in p for a, b in zip(l, l[1:]))
    for (a, b), c in m.items():
        e[a] += c
        s[b] += c
    N = sum(m.values())
    fit = lambda a, b: (m[a, b] + .5) * N / ((e[a] + 1) * (s[b] + 1))
    need = {k: c / len(text) for k, c in collections.Counter(text).items()}
    need, all_words, t, out = need, list(n), iter(text * 3), []
    G = give(n, need, r)
    memo = {}

    def pick(k, last):
        ws = all_words if k is None else G[k]
        key = (k, last)
        if key not in memo:
            memo[key] = np.cumsum([n[w] * (fit(last, w[0]) if last else 1) for w in ws]).tolist()
        return r.choices(ws, cum_weights=memo[key])[0]
    for i, p in enumerate(P):
        if every and i and i % every == 0:
            G = give(n, need, r)
            memo.clear()
        q = []
        for l in p:
            x, last = [], None
            for _ in l:
                w = pick(None if r.random() < junk else next(t), last)
                x.append(w)
                last = w[-1]
            q.append(x)
        out.append(q)
    return out


def one(job):
    name, kind, P = job
    return K.one((name, kind, P, RULES))


def main():
    P, B, J = T.pages(T.copy("ZL")), T.bible(sys.argv[1]), []
    J += [(f"Voynich {c}", "Voynich", T.pages(T.copy(c))) for c in ("ZL", "IT", "RF")]
    for k in ("German", "Latin", "Italian"):
        s = [c for p in B["Bible, " + k] for l in p for w in l for c in T.norm(w)][:60000]
        two = [a + b for a, b in zip(s[::2], s[1::2])]
        for seed in range(5):
            r = lambda: random.Random(f"{k}{seed}")
            J += [(f"{k}, a word for a letter", "code", code(P, s, r())), (f"{k}, half the words junk", "code", code(P, s, r(), .5)),
                  (f"{k}, 3 of 4 words junk", "code", code(P, s, r(), .75)), (f"{k}, a word for two letters", "code", code(P, two, r())),
                  (f"{k}, new table every 4 pages", "code", code(P, s, r(), 0, 4)), (f"{k}, new table every page", "code", code(P, s, r(), 0, 1)),
                  (f"{k}, letters in random order", "nothing", code(P, r().sample(s, len(s)), r()))]
    with cf.ProcessPoolExecutor(8) as ex:
        R = list(ex.map(one, J))
    g = collections.OrderedDict()
    for x in R:
        g.setdefault((x[0], x[1]), []).append((x[4], x[6]))
    out = [(n, k, len(v), float(np.mean([a for a, _ in v])), min(a for a, _ in v), max(a for a, _ in v), float(np.mean([b for _, b in v]))) for (n, k), v in g.items()]
    (ROOT / "meaning/code-or-fake.tsv").write_text("# written by tools/code-or-fake.py\ntext\tkind\ttables\tscore\tlowest\thighest\tsame_in_halves\n" + "\n".join("\t".join(f"{v:.3g}" if isinstance(v, float) else str(v) for v in x) for x in out) + "\n", encoding="utf-8", newline="\n")
    for x in out:
        print(x[0].ljust(36), x[2], " ".join(f"{v:.2f}" for v in x[3:]))


def self_test():
    r = random.Random(0)
    P = [[[r.choice("abcdefgh") + r.choice("mnop") for _ in range(8)] for _ in range(10)] for _ in range(20)]
    s = [r.choice("etaoin") for _ in range(4000)]
    Q = code(P, s, random.Random(1))
    G = give(collections.Counter(w for p in P for l in p for w in l), {k: c / len(s) for k, c in collections.Counter(s).items()}, random.Random(1))
    back = {w: k for k, ws in G.items() for w in ws}
    got = [back[w] for p in Q for l in p for w in l]
    assert [len(l) for p in Q for l in p] == [8] * 200 and got == s[:1600]
    print("self-test: 2 of 2, the message reads back")


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main()
