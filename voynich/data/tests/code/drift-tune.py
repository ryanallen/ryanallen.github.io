"""Search for the settings of tools/drift-write.py whose fakes come closest to the Voynich on every rule at once.

    python voynich/tools/drift-tune.py FOLDER DIR PYTHON ROUNDS [START.json]     FOLDER as in texts_all.py; PYTHON has numpy, pandas and scipy

Each round tries 12 settings, writes two fakes with each, scores them against the Voynich on the odd leaves only, keeps the best settings, and
mixes and nudges them for the next round. START.json, such as the winner of tools/drift-playoff.py, is the first guess; a
setting in it that is not in SET, such as skip, stays fixed. The even leaves are for tools/drift-fake.py afterwards. A miss is counted in steps, a step being about how much two fakes with the
same settings differ. DIR/tried.jsonl holds every try, so a stopped search goes on where it was.
"""
import collections, concurrent.futures as cf, importlib, json, math, os, pathlib, random, re, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid
B = importlib.import_module("best-fake")
MID = importlib.import_module("middles")
MORE = importlib.import_module("more-texts")
I = B.I
DIR = pathlib.Path(sys.argv[2]).resolve()
QUIM = grid.ROOT / "sources/controls/quimqu-skribe/repo/scribe/manuscript_out"
# setting: lowest, highest, first guess
SET = dict(patch=(0, .9, .5), across=(.5, 7, 2.8), down=(.3, 5, 1.3), wide=(0, .4, .1), tired=(0, .15, .05), longer=(0, 2.5, .7), tall=(3, 25, 9), side=(1, 20, 4), line=(0, 1, .2), requ=(0, 1, .5), recall=(0, .2, .03), stay=(0, .95, .5), fade=(1, 80, 20), seen=(0, 1, .3),
           slip=(0, .4, .1), r_copy=(.02, .5, .2), r_mod=(.05, .8, .4), tau=(.7, 10, 3), vert_bonus=(.5, 4, 1.2), ff_beta=(0, 1.2, .4), famrep_adj=(.1, 2, .5))
STEP = dict(joining=.006, over_line=.004, q_partner=.03, two=60, three=8, three_far=6, different=110, long=.008, look=.012, guess=.004, front=6,
            **{f"near{i}": .4 for i in range(6)}, **{f"near{i}": .3 for i in range(6, 10)}, **{"same_" + c: .01 for c in ("e", "[ktpf]", "o", "d", "i", "ch|sh")})
FIX = {}


def half(path, odd):
    MID.B.OUT = path.parent
    g = MID.fake(path.stem)
    return [p for k, p in g.items() if int((re.match(r"f(\d+)", k) or [0, 86])[1]) % 2 == odd]


def phrases(P, k):
    c = collections.defaultdict(list)
    for i, p in enumerate(P):
        for l in p:
            for j in range(len(l) - k + 1):
                c[tuple(l[j:j + k])].append(i)
    v = [x for x in c.values() if len(x) > 1]
    return sum(map(len, v)), sum(len(x) for x in v if max(x) - min(x) >= 5)


def measure(job):
    path, odd = job
    P, r = half(path, odd), random.Random(1)
    two, (three, far) = phrases(P, 2)[0], phrases(P, 3)
    q = I.partner(P, "q")
    n = collections.Counter(I.flat(P))
    cor = lambda Q: I.W.cor([(len(u), len(v)) for u, v in I.adjacent(Q) if I.off(u, v) > 1])
    x, m, _ = I.over(cor, P, 10)
    out = dict(joining=I.J.tie([(a[-1], b[0]) for a, b in I.adjacent(P)], r), over_line=I.J.tie([(a[-1][-1], b[0][0]) for p in P for a, b in zip(p, p[1:])], r), q_partner=sum(q) / max(1, len(q)), two=two, three=three, three_far=far,
               different=len(n), long=x - m, look=MORE.look(P)[0], guess=MORE.guess(P), front=sum(n[w] >= 5 and n.get("o" + w, 0) >= 5 for w in n))
    out.update({f"near{i}": v for i, v in enumerate(MID.fade_one((path.stem, P))[1])})
    for c in ("e", "[ktpf]", "o", "d", "i", "ch|sh"):
        k = {w: len(re.findall(c, w)) for w in n}
        g = lambda Q: I.W.cor([(k[u], k[v]) for u, v in I.adjacent(Q) if I.off(u, v) > 1])
        x, m, _ = I.over(g, P, 20, key=lambda w: (w[0], w[-1]))
        out["same_" + c] = x - m
    return out


def loss(m, real):
    return sum(min(((m[k] - real[k]) / STEP[k]) ** 2, 60) for k in STEP) / len(STEP)


def child(best, r, near):
    if r.random() < .12 or len(best) < 4:
        s = {k: g + (hi - lo) * r.gauss(0, near) for k, (lo, hi, g) in SET.items()}
    else:
        a, b = r.sample(best, 2)
        wide = r.choice((.04, .1, .2))
        s = {k: (a[k] if r.random() < .6 else b[k]) + (hi - lo) * (r.gauss(0, wide) if r.random() < .5 else 0) for k, (lo, hi, _) in SET.items()}
    return {k: round(min(hi, max(lo, s[k])), 4) for k, (lo, hi, _) in SET.items()}


def job(name, seed, s):
    o = {k: v for k, v in s.items() if k != "famrep_adj"}
    return dict(name=name, seed=seed, adj_boost=s["famrep_adj"], **o)


def write(jobs, workers=10):
    low = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
    run = []
    for w in range(workers):
        part = jobs[w::workers]
        if part:
            f = DIR / f"jobs{w}.json"
            f.write_text(json.dumps(part), encoding="utf-8")
            run.append(subprocess.Popen([sys.argv[3], "-X", "utf8", str(grid.ROOT / "tools/drift-write.py"), str(DIR / "text"), str(f)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=low, env={**os.environ, "PYTHONHASHSEED": "0"}))
    for p in run:
        e = p.communicate()[1]
        if p.returncode:
            sys.exit(e.decode("utf-8", "replace")[-900:])


def main():
    (DIR / "text").mkdir(parents=True, exist_ok=True)
    log = DIR / "tried.jsonl"
    tried = [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
    near = .22
    if len(sys.argv) > 5:
        near = .1
        for k, v in json.loads(pathlib.Path(sys.argv[5]).read_text(encoding="utf-8")).items():
            if k in SET:
                SET[k] = (*SET[k][:2], v)
            else:
                FIX[k] = v
    with cf.ProcessPoolExecutor(10) as ex:
        real = ex.submit(measure, (QUIM / "real.txt", 1)).result()
        print("Voynich:", {k: round(v, 3) for k, v in real.items()}, flush=True)
        for rnd in range(int(sys.argv[4])):
            r = random.Random(1000 + len(tried))
            best = [t["set"] for t in sorted(tried, key=lambda t: t["loss"])[:6]]
            jobs, sets = [], []
            for i in range(12):
                s = {**child(best, r, near), **FIX}
                sets.append(s)
                jobs += [job(f"t{i}_{b}", 2 * (len(tried) + i) + b + 20000, s) for b in (0, 1)]
            write(jobs)
            M = list(ex.map(measure, [(DIR / f"text/{j['name']}.txt", 1) for j in jobs]))
            for i, s in enumerate(sets):
                two = M[2 * i:2 * i + 2]
                t = dict(loss=sum(loss(m, real) for m in two) / 2, set=s, got={k: sum(m[k] for m in two) / 2 for k in STEP})
                tried.append(t)
                with open(log, "a", encoding="utf-8") as f:
                    f.write(json.dumps(t) + "\n")
            b = min(tried, key=lambda t: t["loss"])
            print(f"round {rnd + 1}, {len(tried)} tried, best {b['loss']:.2f}", flush=True)
    print("\nbest settings", b["set"])
    for k in STEP:
        print("  ", k.ljust(11), f"Voynich {real[k]:9.4g} | fake {b['got'][k]:9.4g} | off by {(b['got'][k] - real[k]) / STEP[k]:+.1f} steps")


if __name__ == "__main__":
    main()
