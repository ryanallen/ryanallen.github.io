"""Check repeat scores and earlier tests together on the same generated pages.

    python tools/maker-both.py sources/corpora SCRATCH

Use maker-try.py first for the odd books.
"""
from concurrent.futures import ProcessPoolExecutor
import csv
import importlib
from pathlib import Path
import re
import statistics as st
import sys
from unittest.mock import patch

trial = importlib.import_module("maker-try")
d = importlib.import_module("drift-tune")


def test(job):
    path, odd, keys, name, seed, generate, groups, goal = job
    if generate:
        _, _, pages = trial.make((keys, name, seed, path))
    else:
        pages = trial.maker.made(path, set(keys))
    assert set(pages) == set(keys)
    counts = trial.counts(pages, groups)
    error = st.mean(abs(x-y)/(.1*y if i%3==0 else 1) for i,(x,y) in enumerate(zip(counts, goal)))
    return error, d.measure((path, odd))


def compare(folder, pool, odd, names, seeds, out, generate=False):
    use, real = trial.maker.working()
    keys = [k for k in use if (86 if k=="fRos" else int(re.match(r"f(\d+)", k)[1]))%2==odd]
    groups = {s:[k for k in keys if use[k]==s] for s in "AB"}
    goal = trial.counts(real, groups)
    ref = {}
    for line in d.MID.T.R:
        if line["page"] in keys:
            ref.setdefault(line["page"], []).append(line["w"])
    assert set(keys)==set(ref)
    with patch.object(d, "half", return_value=list(ref.values())):
        target = d.measure((folder/"working.txt", odd))
    jobs = [(folder/f"writer-{list(trial.options).index(name)}-{seed}.txt",
             odd, keys, name, seed, generate, groups, goal) for name in names for seed in seeds]
    scores = {name:[] for name in names}
    for job,(repeat,values) in zip(jobs, pool.map(test, jobs)):
        name,seed = job[3:5]
        scores[name].append((repeat,d.loss(values,target)))
        out.append(["Odd leaves" if odd else "Even leaves",name,seed,
                    *[f"{v:.7f}" for v in scores[name][-1]]])
    averages = {k:list(map(st.mean, zip(*v))) for k,v in scores.items()}
    base = averages["Usual"]
    for k,v in scores.items():
        print(odd,k,averages[k], [sum(a[i]<b[i] for a,b in zip(v,scores["Usual"])) for i in (0,1)],flush=True)
    passed = [k for k,v in averages.items() if all(x<y for x,y in zip(v,base))]
    return min(passed, key=lambda k:sum(x/y for x,y in zip(averages[k],base)), default=None)


def main():
    folder = Path(sys.argv[2]).resolve()
    out = []
    with ProcessPoolExecutor(6) as pool:
        pick = compare(folder,pool,1,["Usual","More","Closer","More and closer"],range(17800,17806),out)
        if pick:
            compare(folder,pool,0,["Usual",pick],range(18100,18112),out,True)
    with (trial.root/"meaning/maker-both.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("leaves version seed repeats previous".split())
        writer.writerows(out)


if __name__ == "__main__":
    main()
