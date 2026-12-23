"""The best settings from tools/drift-tune.py against each other, on new fakes, until one is left.

    python voynich/tools/drift-playoff.py FOLDER DIR PYTHON TRIED.jsonl[:sharp=0] ... [--seed N]     arguments as in drift-tune.py

One good score can be luck, so nothing from the search counts here. The 8 best of each search enter. Each round writes new fakes for everyone
left, the same seeds for all, adds them to the average, and drops the worst half: 3 fakes each, then 3 more, 6 more and 8 more. Up to here
only the odd leaves are read. Then the last two and the skribe as quimqu made it are scored once on the even leaves, which no search has seen.
A name=value after a colon is given to every setting of that search. Writes meaning/drift-playoff.tsv and DIR/winner.json.
A setting that has been in a playoff before needs a new --seed, or its old luck comes back with it.
"""
import concurrent.futures as cf, importlib, json, pathlib, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
D = importlib.import_module("drift-tune")
ROUNDS = (3, 3, 6, 8)
SEED = int(sys.argv.pop(sys.argv.index("--seed") + 1)) if "--seed" in sys.argv else 5000
if "--seed" in sys.argv:
    sys.argv.remove("--seed")


def main():
    (D.DIR / "text").mkdir(parents=True, exist_ok=True)
    team = {}
    for n, a in enumerate(sys.argv[4:]):
        path, _, more = a.partition(".jsonl")
        extra = {k: float(v) for k, v in (x.split("=") for x in more.strip(":").split(",") if x)}
        T = sorted((json.loads(l) for l in open(path + ".jsonl", encoding="utf-8")), key=lambda t: t["loss"])[:8]
        for i, t in enumerate(T):
            team[f"s{n + 1}n{i + 1}"] = dict(set=t["set"], extra=extra, search=t["loss"], got=[])
    rows, seed = [], SEED
    with cf.ProcessPoolExecutor(10) as ex:
        real = [ex.submit(D.measure, (D.QUIM / "real.txt", odd)).result() for odd in (0, 1)]
        left = list(team)
        for rnd, books in enumerate(ROUNDS, 1):
            jobs = [{**D.job(f"{k}_{seed + b}", seed + b, team[k]["set"]), **team[k]["extra"]} for b in range(books) for k in left]
            D.write(jobs)
            for j, m in zip(jobs, ex.map(D.measure, [(D.DIR / f"text/{j['name']}.txt", 1) for j in jobs])):
                team[j["name"].split("_")[0]]["got"].append(D.loss(m, real[1]))
            seed += books
            left.sort(key=lambda k: st.mean(team[k]["got"]))
            print(f"\nround {rnd}: {books} new fakes each", flush=True)
            for i, k in enumerate(left):
                g = team[k]["got"]
                keep = i < max(2, len(left) // 2)
                print("  ", k, f"average {st.mean(g):5.2f} over {len(g)} (give or take {st.stdev(g) / len(g) ** .5:.2f}) | in the search {team[k]['search']:.2f}", "" if keep else "| out", flush=True)
                rows.append(["odd", str(rnd), k, str(len(g)), f"{st.mean(g):.3f}", f"{st.stdev(g):.3f}", f"{team[k]['search']:.3f}"])
            left = left[:max(2, len(left) // 2)]
        (D.DIR / "winner.json").write_text(json.dumps({**team[left[0]]["set"], **team[left[0]]["extra"]}), encoding="utf-8")
        plain = [dict(name=f"plain_{SEED + 4000 + b}", seed=SEED + 4000 + b) for b in range(10)]
        jobs = [{**D.job(f"{k}_{SEED + 4000 + b}", SEED + 4000 + b, team[k]["set"]), **team[k]["extra"]} for k in left for b in range(10)] + plain
        D.write(jobs)
        got = {}
        for j, m in zip(jobs, ex.map(D.measure, [(D.DIR / f"text/{j['name']}.txt", 0) for j in jobs])):
            got.setdefault(j["name"].split("_")[0], []).append(m)
    print("\nthe exam, even leaves, 10 new fakes each")
    for k, M in got.items():
        g = [D.loss(m, real[0]) for m in M]
        print("  ", k.ljust(6), f"{st.mean(g):5.2f} (give or take {st.stdev(g) / len(g) ** .5:.2f})")
        rows.append(["even", "exam", k, str(len(g)), f"{st.mean(g):.3f}", f"{st.stdev(g):.3f}", ""])
    print("\nthe winner,", left[0], {**team[left[0]]["set"], **team[left[0]]["extra"]})
    for r in D.STEP:
        v, w, p = real[0][r], [m[r] for m in got[left[0]]], [m[r] for m in got["plain"]]
        print("  ", r.ljust(11), f"Voynich {v:9.4g} | winner {st.mean(w):9.4g} ({min(w):.4g} to {max(w):.4g}) {'in ' if min(w) <= v <= max(w) else 'OUT'} | plain {st.mean(p):9.4g} {'in' if min(p) <= v <= max(p) else 'OUT'}")
        rows.append(["even", r, "Voynich " + f"{v:.4g}", "10", f"{st.mean(w):.4g}", f"{min(w):.4g} to {max(w):.4g}", f"plain {st.mean(p):.4g}"])
    (D.grid.ROOT / "meaning/drift-playoff.tsv").write_text("# written by tools/drift-playoff.py\nleaves\tround_or_rule\twho\tfakes\taverage\tspread\tin_the_search\n" + "\n".join("\t".join(r) for r in rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
