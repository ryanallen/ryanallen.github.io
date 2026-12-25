"""Test favoring the previous line within one style of writing.

    python tools/maker-above.py sources/corpora SCRATCH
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
NAMES = ("Usual","B alone","A alone")
where = "  if(!keys.has(key))return;"
assert trial.node.count(where)==1
trial.node = trial.node.replace(where,where+"""
  w.p.vert_bonus=T.settings.vert_bonus*(params.option.favor===T.pages[i][2]?2:1);
""")
trial.options.update({"B alone":{"favor":"B"},"A alone":{"favor":"A"}})


def test(job):
    path, odd, keys, name, seed, groups, goal = job
    _, _, pages = trial.make((keys, name, seed, path))
    counts = trial.counts(pages, groups)
    error = st.mean(abs(x-y)/(.1*y if i%3==0 else 1) for i,(x,y) in enumerate(zip(counts, goal)))
    return error, d.measure((path, odd)), counts[3]


def compare(folder, pool, odd, names, seeds, out):
    use, real = trial.maker.working()
    keys = [k for k in use if (86 if k=="fRos" else int(re.match(r"f(\d+)", k)[1]))%2==odd]
    groups = {s:[k for k in keys if use[k]==s] for s in "AB"}
    goal = trial.counts(real, groups)
    ref = {}
    for line in d.MID.T.R:
        if line["page"] in keys:
            ref.setdefault(line["page"], []).append(line["w"])
    assert set(keys)==set(ref)
    with patch.object(d,"half",return_value=list(ref.values())):
        target = d.measure((folder/"working.txt",odd))
    jobs = [(folder/f"above-{NAMES.index(name)}-{seed}.txt",odd,keys,name,seed,groups,goal)
            for name in names for seed in seeds]
    scores = {name:[] for name in names}
    for job,(repeat,values,b) in zip(jobs,pool.map(test,jobs)):
        name,seed = job[3:5]
        scores[name].append((repeat,d.loss(values,target),abs(b-goal[3])))
        out.append(["Odd leaves" if odd else "Even leaves",name,seed,goal[3],b,
                    *[f"{v:.7f}" for v in scores[name][-1]]])
    averages = {k:list(map(st.mean,zip(*v))) for k,v in scores.items()}
    for k,v in scores.items():
        print(odd,k,averages[k],"sd",list(map(st.stdev,zip(*v))),
              [sum(a[i]<b[i] for a,b in zip(v,scores["Usual"])) for i in range(3)],flush=True)
    return all(a<b for a,b in zip(averages["B alone"],averages["Usual"]))


def main():
    folder = Path(sys.argv[2]).resolve()
    folder.mkdir(exist_ok=True,parents=True)
    out = []
    with ProcessPoolExecutor(6) as pool:
        if compare(folder,pool,1,NAMES,range(17800,17806),out):
            compare(folder,pool,0,NAMES[:2],range(18200,18212),out)
    with (trial.root/"meaning/maker-above.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("leaves version seed target rate repeats previous miss".split())
        writer.writerows(out)


if __name__=="__main__":
    main()
