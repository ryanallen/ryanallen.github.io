"""Test keeping each style's writing choices and memory separate.

    python tools/maker-split.py sources/corpora SCRATCH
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
NAMES = ("Usual","Separate","Separate and favor B","Separate and favor A")
trial.options.update({name:{"split":True, "favor":style} for name,style in zip(NAMES[1:],["","B","A"])})
constructor = "const w=new Writer(T,params.seed,params.option);"
where = "  if(!keys.has(key))return;"
assert trial.node.count(constructor)==trial.node.count(where)==1
trial.node = trial.node.replace(constructor,"""
const first=new Writer(T,params.seed);
const second=params.option.split?new Writer(T,(params.seed+1000000)>>>0):first;
""").replace(where,where+"""
  const kind=T.pages[i][2];
  if(kind!=='A' && kind!=='B')throw Error('Expected a writing group');
  const w=kind==='A'?first:second;
  w.p.vert_bonus=T.settings.vert_bonus*(params.option.favor===kind?2:1);
""")


def filename(folder,name,seed):
    return folder/f"split-{NAMES.index(name)}-{seed}.txt"


def test(job):
    folder,odd,keys,name,seed,groups,goal = job
    path = filename(folder,name,seed)
    _, _, pages = trial.make((keys,name,seed,path))
    counts = trial.counts(pages,groups)
    error = st.mean(abs(x-y)/(.1*y if i%3==0 else 1) for i,(x,y) in enumerate(zip(counts,goal)))
    return error,d.measure((path,odd)),counts[3]


def verify(folder,seed,groups,keys):
    def read(name,group):
        with filename(folder,name,seed).open("rb") as f:
            return [line for line in f if line[1:].split(b".",1)[0].decode() in groups[group]]
    trial.make((keys,NAMES[3],seed,filename(folder,NAMES[3],seed)))
    for group,opposite,same in (("A",2,3),("B",3,2)):
        old = read(NAMES[1],group)
        assert old and old==read(NAMES[opposite],group)
        assert old!=read(NAMES[same],group)


def compare(folder,pool,odd,names,seeds,out):
    use,real = trial.maker.working()
    keys = [k for k in use if (86 if k=="fRos" else int(re.match(r"f(\d+)",k)[1]))%2==odd]
    groups = {s:[k for k in keys if use[k]==s] for s in "AB"}
    goal = trial.counts(real,groups)
    ref = {}
    for line in d.MID.T.R:
        if line["page"] in keys:
            ref.setdefault(line["page"],[]).append(line["w"])
    assert set(keys)==set(ref)
    with patch.object(d,"half",return_value=list(ref.values())):
        target = d.measure((folder/"working.txt",odd))
    jobs = [(folder,odd,keys,name,seed,groups,goal) for name in names for seed in seeds]
    scores = {name:[] for name in names}
    for job,(repeat,values,b) in zip(jobs,pool.map(test,jobs)):
        name,seed = job[3:5]
        scores[name].append((repeat,d.loss(values,target),abs(b-goal[3])))
        out.append(["Odd leaves" if odd else "Even leaves",name,seed,goal[3],b,
                    *[f"{v:.7f}" for v in scores[name][-1]]])
    if odd:
        for seed in seeds:
            verify(folder,seed,groups,keys)
    averages = {k:list(map(st.mean,zip(*v))) for k,v in scores.items()}
    for k,v in scores.items():
        print(odd,k,averages[k],[sum(a[i]<b[i] for a,b in zip(v,scores["Usual"])) for i in range(3)],flush=True)
    return [k for k in names if all(a<b for a,b in zip(averages[k],averages["Usual"]))]


def main():
    folder = Path(sys.argv[2]).resolve()
    folder.mkdir(exist_ok=True,parents=True)
    out = []
    with ProcessPoolExecutor(5) as pool:
        passed = compare(folder,pool,1,NAMES[:3],range(18400,18412),out)
        if passed:
            compare(folder,pool,0,["Usual",*passed],range(18500,18512),out)
    with (trial.root/"meaning/maker-split.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("leaves version seed target rate repeats previous miss".split())
        writer.writerows(out)


if __name__=="__main__":
    main()
