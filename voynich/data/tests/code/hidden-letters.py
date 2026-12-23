"""Do Voynich words stand for hidden letters? Sort the words into groups by what comes before and after them, without knowing the language.

    python voynich/tools/hidden-letters.py FOLDER TEXTS OUT.tsv WHAT ...     FOLDER as in texts_all.py; TEXTS: a folder of books from piece-codes.py

A last argument --only=PATTERN keeps the books whose names match.

WHAT is a number of groups, or a language (Latin, Italian, German) whose letters the groups must follow each other like. A language can have
-back after it (its letters in reverse order, a language nobody writes), -some (only some words carry a letter; the others are filler, all from one
group, and the next letter follows the last real one however much filler stands between; how often filler starts and goes on is learned), -some-told (the same, but books with a message start from the right answer: if the message shows
then, and scores higher than what the search found by itself on the learning pages, a better search could find it), -some-hard (the same, but the hold on the common words
starts at one word and tightens 3% a round, and the best of 8 starts is kept: slower, and it gets stuck far less), -some-many (the hard search from MANY starts at once on the graphics card,
then MIX rounds that take the best answers, give a third of their words new random groups and search again) and :PULL, how hard each group is held to the common words (in words; 1 is hardly at all). Pages written the second way only, because the
coded books have a separate key for each way.

If about one letter hides in each word, many words mean the same letter, and the letters follow each other the way they do in a language. A hidden
Markov model finds such groups: each group has its own words, and a chance of following each other group. It learns on four fifths of the pages
and is scored on the rest, in bits a word, against a model with one group (which knows only how common each word is). The gain is how much the
order of the groups helps. Each text is also run with its words mixed up inside lines, which keeps pages and lines and loses the order; the gain
less that is what the order of words is worth. A second mix is harder: words only trade places with words on the same page that start and end
with the same letters and stand in the same part of a line (first, last or between), so every spelling habit at the joins stays. The gain less
that is what is left once spelling is taken out. Words seen fewer than 3 times in the learning pages count as one word. Five splits, best of 3
starts by the learning pages only.

Books with a message: names in TEXTS/keys.json, {name: [the hidden pieces in order]}, are also scored by how well the groups match the pieces
hidden in them (the share of what a piece could tell that the group does tell).
"""
import collections, concurrent.futures as cf, csv, importlib, json, pathlib, random, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
ROOT = pathlib.Path(__file__).resolve().parents[1]
FOLDS, STARTS, ROUNDS = 5, 3, 60
MANY, MIX = 384, 6


def learn(seqs, V, K, seed, pull=.5, known=None):
    """Baum-Welch with every line padded into one array. known: start and move chances to keep. Returns start, move and word chances."""
    r = np.random.default_rng(seed)
    n, T = len(seqs), max(map(len, seqs))
    X, M = np.zeros((n, T), int), np.zeros((n, T), bool)
    for i, s in enumerate(seqs):
        X[i, :len(s)], M[i, :len(s)] = s, True
    count = np.bincount(X[M], minlength=V).astype(float)
    B = r.dirichlet(np.ones(K) * .5, V).T * (count + .1)
    B /= B.sum(1, keepdims=True)
    S, A = known or (np.full(K, 1 / K), r.dirichlet(np.ones(K) * 5, K))
    for _ in range(ROUNDS):
        like, g, a, s = pass_(X, M, S, A, B)
        B = np.zeros((V, K))
        np.add.at(B, X[M], g[M])
        B = (B.T + pull * (count / count.sum())[None])
        B /= B.sum(1, keepdims=True)
        if not known:
            A = (a + .5) / (a + .5).sum(1, keepdims=True)
            S = (s + .5) / (s + .5).sum()
    return S, A, B, like


def learn_some(seqs, V, K, seed, pull, known, right=None, hard=False):
    """Like learn with known moves, for a message in only some of the words. States: K letters, then K times filler, one for each letter it waits on."""
    r = np.random.default_rng(seed)
    n, T = len(seqs), max(map(len, seqs))
    X, M = np.zeros((n, T), int), np.zeros((n, T), bool)
    for i, s in enumerate(seqs):
        X[i, :len(s)], M[i, :len(s)] = s, True
    count = np.bincount(X[M], minlength=V).astype(float)
    B = r.dirichlet(np.ones(K + 1) * .5, V).T * (count + .1)
    if right is not None:  # the true letter behind each word, K for filler
        B = np.zeros((V, K + 1))
        np.add.at(B, (X[M], right), 1)
        B = B.T + .01 * (count / count.sum())[None]
    B /= B.sum(1, keepdims=True)
    (S, A), q = known, np.array([.5, .5, .5])  # filler at the start of a line, after a letter, after filler
    wide = lambda B: np.vstack([B[:K], np.repeat(B[K:], K, 0)])

    def moves():
        I = np.eye(K)
        return np.r_[(1 - q[0]) * S, q[0] * S], np.block([[(1 - q[1]) * A, q[1] * I], [(1 - q[2]) * A, q[2] * I]])
    for i in range(160 if hard else ROUNDS):
        S2, A2 = moves()
        like, g, a, s = pass_(X, M, S2, A2, wide(B))
        B = np.zeros((V, K + 1))
        np.add.at(B, X[M], np.c_[g[M][:, :K], g[M][:, K:].sum(1)])
        B = B.T + (min(pull, 1.03 ** i) if hard else pull) * (count / count.sum())[None]
        B /= B.sum(1, keepdims=True)
        q = np.array([(s[K:].sum() + 1) / (s.sum() + 2), (a[:K, K:].sum() + 1) / (a[:K].sum() + 2), (a[K:, K:].sum() + 1) / (a[K:].sum() + 2)])
    return *moves(), wide(B), like


def learn_many(seqs, V, K, pull, known, starts=MANY, mix=MIX, seed=0, tell=None):
    """learn_some with hard, from many starts at once on the graphics card. Returns the best by the learning pages."""
    import torch
    dev, F = "cuda", torch.float32
    n, T = len(seqs), max(map(len, seqs))
    X, M = torch.zeros((n, T), dtype=torch.long, device=dev), torch.zeros((n, T), dtype=torch.bool, device=dev)
    for i, s in enumerate(seqs):
        X[i, :len(s)], M[i, :len(s)] = torch.tensor(s, device=dev), True
    count = torch.bincount(X[M], minlength=V).to(F)
    common, G = count / count.sum(), torch.Generator(dev).manual_seed(seed)
    S0, A0 = (torch.tensor(k, dtype=F, device=dev) for k in known)
    I, at = torch.eye(K, device=dev), X[M]

    def fresh(R):
        z = torch._standard_gamma(torch.full((R, V, K + 1), .5, device=dev), generator=G) + 1e-9
        B = (z / z.sum(2, keepdim=True)).transpose(1, 2) * (count + .1)
        return B / B.sum(2, keepdim=True)

    def moves(q):
        R = len(q)
        s = torch.cat([(1 - q[:, :1]) * S0, q[:, :1] * S0], 1)
        a = torch.cat([torch.cat([(1 - q[:, 1, None, None]) * A0, q[:, 1, None, None] * I.expand(R, K, K)], 2),
                       torch.cat([(1 - q[:, 2, None, None]) * A0, q[:, 2, None, None] * I.expand(R, K, K)], 2)], 1)
        return s, a

    def run(B, q, rounds, slow):
        R = len(B)
        for i in range(rounds):
            s, A = moves(q)
            W = torch.cat([B[:, :K], B[:, K:].expand(R, K, V)], 1)
            E = W.transpose(1, 2)[:, X]  # start, line, place, state
            f, c = [], []
            for j in range(T):
                x = (s[:, None] if j == 0 else f[-1] @ A) * E[:, :, j]
                k = torch.where(M[None, :, j], x.sum(2), 1.).clamp_min(1e-30)
                f.append(torch.where(M[None, :, j, None], x / k[..., None], 0.)); c.append(k)
            b, a, g = torch.ones_like(f[0]), torch.zeros_like(A), [None] * T
            g[T - 1] = f[T - 1]
            for j in range(T - 2, -1, -1):
                on = M[None, :, j + 1, None]
                z = torch.where(on, E[:, :, j + 1] * b / c[j + 1][..., None], 0.)
                a = a + (f[j].transpose(1, 2) @ z) * A
                b = torch.where(on, z @ A.transpose(1, 2), 1.)
                g[j] = f[j] * b
            like = torch.stack(c, 2).log2().double().sum((1, 2))
            g = torch.stack(g, 2)
            g = g / g.sum(3, keepdim=True).clamp_min(1e-30)
            first = g[:, :, 0].sum(1)
            h = g[:, M]
            h = torch.cat([h[..., :K], h[..., K:].sum(2, keepdim=True)], 2)
            B = torch.zeros((R, V, K + 1), device=dev).index_add_(1, at, h).transpose(1, 2)
            B = B + (min(pull, 1.03 ** i) if slow else pull) * common
            B = B / B.sum(2, keepdim=True)
            q = torch.stack([(first[:, K:].sum(1) + 1) / (first.sum(1) + 2), (a[:, :K, K:].sum((1, 2)) + 1) / (a[:, :K].sum((1, 2)) + 2), (a[:, K:, K:].sum((1, 2)) + 1) / (a[:, K:].sum((1, 2)) + 2)], 1)
        return B, q, like

    def all_of(B, rounds, slow):
        got = [run(x, torch.full((len(x), 3), .5, device=dev), rounds, slow) for x in B.split(48)]
        return [torch.cat(v) for v in zip(*got)]
    B, q, like = all_of(fresh(starts), 160, True)
    for m in range(mix + 1):
        o = like.argsort(descending=True)[:16]
        B, q, like = B[o], q[o], like[o]
        if tell:
            tell(m, B, q, like)
        if m == mix:
            break
        N = B.repeat(6, 1, 1)
        new = torch.rand((len(N), 1, V), device=dev, generator=G) < 1 / 3
        N = torch.where(new, fresh(len(N)), N)
        N, q2, l2 = all_of(N / N.sum(2, keepdim=True), 100, False)
        B, q, like = torch.cat([B, N]), torch.cat([q, q2]), torch.cat([like, l2])
    s, A = moves(q[:1])
    W = torch.cat([B[0, :K], B[0, K:].expand(K, V)]).double()
    return *(np.array(x.double().tolist()) for x in (s[0], A[0], W)), float(like[0])


def pass_(X, M, S, A, B):
    n, T = X.shape
    E = B.T[X]
    f, c = np.zeros((n, T, len(S))), np.ones((n, T))
    for t in range(T):
        q = (S if t == 0 else f[:, t - 1] @ A) * E[:, t]
        c[:, t] = np.where(M[:, t], q.sum(1), 1)
        f[:, t] = np.where(M[:, t, None], q / np.maximum(c[:, t, None], 1e-300), 0)
    b = np.ones((n, T, len(S)))
    a = np.zeros_like(A)
    for t in range(T - 2, -1, -1):
        on = M[:, t + 1]
        z = E[:, t + 1] * b[:, t + 1] / c[:, t + 1, None]
        b[:, t] = np.where(on[:, None], z @ A.T, 1)
        a += (f[on, t].T @ z[on]) * A
    g = f * b
    g /= np.maximum(g.sum(2, keepdims=True), 1e-300)
    return np.log2(c[M]).sum(), g, a, g[:, 0].sum(0)


def told(groups, pieces):
    """Share of what a piece could tell (its entropy) that the group tells, less the same with the pieces mixed up."""
    def mi(a, b):
        n, ab, x, y = len(a), collections.Counter(zip(a, b)), collections.Counter(a), collections.Counter(b)
        return sum(v / n * np.log2(v * n / x[i] / y[j]) for (i, j), v in ab.items())
    H = -sum(v / len(pieces) * np.log2(v / len(pieces)) for v in collections.Counter(pieces).values())
    mixed = pieces[:]
    random.Random(1).shuffle(mixed)
    return (mi(groups, pieces) - mi(groups, mixed)) / H


def one(job):
    name, P, what, mixed, key, lang = job
    pull = float((what.split(":") + [".5"])[1])
    K, known = (len(lang[0]), lang[:2]) if lang else (int(what.split(":")[0]), None)
    some = "-some" in what
    r = random.Random(7)
    flat, at = [], 0
    for p, page in enumerate(P):
        for l in page:
            l = list(zip(l, key[at:at + len(l)] if key else [None] * len(l)))
            at += len(l)
            if mixed == 1:
                r.shuffle(l)
            flat.append((p, [w for w, _ in l], [k for _, k in l]))
    if mixed == 2:
        same = collections.defaultdict(list)
        for i, (p, l, _) in enumerate(flat):
            for j, w in enumerate(l):
                same[p, w[0], w[-1], 0 if j == 0 else 2 if j == len(l) - 1 else 1].append((i, j))
        for spots in same.values():
            ws = [(flat[i][1][j], flat[i][2][j]) for i, j in spots]
            r.shuffle(ws)
            for (i, j), (w, k) in zip(spots, ws):
                flat[i][1][j], flat[i][2][j] = w, k
    order = list(range(len(P)))
    random.Random(11).shuffle(order)
    gain, match, ahead = [], [], []
    for fold in range(FOLDS):
        out = set(order[fold::FOLDS])
        seen = collections.Counter(w for p, l, _ in flat if p not in out for w in l)
        ids = {w: i + 1 for i, w in enumerate(w for w, c in seen.items() if c >= 3)}
        num = lambda keep: [[ids.get(w, 0) for w in l] for p, l, _ in flat if (p in out) == keep]
        train, test = num(False), num(True)
        V = len(ids) + 1
        tries = [learn_many(train, V, K, pull, known)] if "-many" in what else [learn_some(train, V, K, s, pull, known, hard=True) for s in range(8)] if "-hard" in what else [(learn_some if some else learn)(train, V, K, s, pull, known) for s in range(STARTS)]
        if "-told" in what and key:
            right = np.array([lang[2].index(x) if x in lang[2] else K for p, l, k in flat if p not in out for x in k])
            blind = max(t[3] for t in tries)
            tries = [learn_some(train, V, K, 0, pull, known, right)]
            ahead.append((tries[0][3] - blind) / len(right))
        S, A, B, _ = max(tries, key=lambda t: t[3])
        c = np.bincount([w for l in train for w in l], minlength=V) + .5
        base = np.log2(c / c.sum())
        X, M = np.zeros((len(test), max(map(len, test))), int), np.zeros((len(test), max(map(len, test))), bool)
        for i, l in enumerate(test):
            X[i, :len(l)], M[i, :len(l)] = l, True
        like, g, _, _ = pass_(X, M, S, A, B)
        gain.append((like - base[X[M]].sum()) / M.sum())
        if key and not mixed:
            match.append(told(np.minimum(np.c_[g[M][:, :K], g[M][:, K:].sum(1)].argmax(1), K).tolist() if some else g[M].argmax(1).tolist(), [x for p, l, k in flat if p in out for x in k]))
    if ahead and not mixed:
        print(f"{name}: on the learning pages the right answer scores {np.mean(ahead):+.4f} bits a word against the search", flush=True)
    return name, what, mixed, float(np.mean(gain)), float(np.std(gain)), float(np.mean(match)) if match else None


def letters(stream):
    """How often each letter comes, and how often each follows each other one."""
    names = sorted(set(stream))
    x = np.array([names.index(c) for c in stream])
    A = np.full((len(names), len(names)), .5)
    np.add.at(A, (x[:-1], x[1:]), 1)
    return A.sum(1) / A.sum(), A / A.sum(1, keepdims=True), names


def book(path, dev, key=None):
    """The working pages of a book, and the hidden piece behind each word of them."""
    g, mine, at = collections.OrderedDict(), [], 0
    for t in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        q = re.match(r"<([^.>]+)\.[^>]*>\s*(.*)", t)
        if q:
            ws = [w for w in re.split(r"[.]|<->", re.sub(r"<[%$]>", "", q[2])) if w]
            if q[1] in dev:
                g.setdefault(q[1], []).append(ws)
                mine += key[at:at + len(ws)] if key else []
            at += len(ws)
    assert not key or at == len(key), (path, at, len(key))
    return list(g.values()), mine or None


def main():
    folder, texts, out = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
    sizes = [a for a in sys.argv[4:] if a[:2] != "--"]
    only = next((a[7:] for a in sys.argv if a.startswith("--only=")), "")
    T = importlib.import_module("texts_all")
    dev = {p for p in T.DEV if T.CUR[p] == "B"}
    langs = {}
    for what in sizes:
        name, _, back = what.split(":")[0].partition("-")
        if not name.isdigit():
            T.cut.__defaults__ = (60000,)
            s = [c for p in T.bible(folder)["Bible, " + name] for l in p for w in l for c in re.sub(r"[\W\d_]", "", w.lower())]
            langs[what] = letters(s[::-1] if "back" in back else s)
    keys = json.loads((texts / "keys.json").read_text(encoding="utf-8"))
    books = [("Voynich", T.pages([l for l in T.copy("ZL") if l["page"] in dev]), None), ("Voynich, second typed copy", T.pages([l for l in T.copy("IT") if l["page"] in dev]), None)]
    books += [(n, *book(texts / f"{n}.txt", dev, k)) for n, k in keys.items()]
    books += [("fake " + f.stem[-1], *book(f, dev)) for f in sorted((ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out").glob("scribe_seed*.txt"))]
    books = [b for b in books if re.search(only, b[0])]
    jobs = [(n, P, K, m, k, langs.get(K)) for n, P, k in books for K in sizes for m in (0, 1, 2)]
    with cf.ProcessPoolExecutor(2 if any("-many" in k for k in sizes) else 10) as ex:
        R = list(ex.map(one, jobs))
    got = {(n, K, m): (g, s, t) for n, K, m, g, s, t in R}
    rows = [dict(text=n, groups=K, gain=f"{got[n, K, 0][0]:.4f}", spread=f"{got[n, K, 0][1]:.4f}", mixed=f"{got[n, K, 1][0]:.4f}", order=f"{got[n, K, 0][0] - got[n, K, 1][0]:.4f}", same_ends=f"{got[n, K, 2][0]:.4f}", beyond_spelling=f"{got[n, K, 0][0] - got[n, K, 2][0]:.4f}",
                 letters_found="" if got[n, K, 0][2] is None else f"{got[n, K, 0][2]:.3f}") for n, _, _ in books for K in sizes]
    with open(ROOT / out, "w", encoding="utf-8", newline="") as f:
        f.write("# written by tools/hidden-letters.py\n")
        w = csv.DictWriter(f, list(rows[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for q in rows:
        print(*q.values(), sep="\t")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
