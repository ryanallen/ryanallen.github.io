"""Try easing off on the plant pages written in A.

    python tools/maker-plant.py sources/corpora SCRATCH
"""
from concurrent.futures import ProcessPoolExecutor
import csv
import importlib
from pathlib import Path
import sys

trial = importlib.import_module("maker-try")
node = trial.node
fit = importlib.import_module("maker-fit")
where = "  if(!keys.has(key))return;"
assert node.count(where)==1
trial.node = node.replace(where,where+"""
  w.p.room=params.option.plants.includes(key)?params.option.herb:params.option.other;
""")
fit.NAMES = ["Usual","Large","Ease off on plants"]
_,groups = fit.room.source()
for name,herb,other in zip(fit.NAMES,(0,.24,.16),(0,.24,.24)):
    trial.options[name] = {"plants":groups["Plant pages in A"],"herb":herb,"other":other}


def main():
    out = []
    folder = Path(sys.argv[2]).resolve()
    folder.mkdir(exist_ok=True,parents=True)
    with ProcessPoolExecutor(5) as pool:
        fit.compare(pool,folder,0,fit.NAMES,range(20200,20212),out)
    with (trial.root/"meaning/maker-plant.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("leaves version seed plant other fakeplant fakeother miss repeats earlier".split())
        writer.writerows(out)


if __name__=="__main__":
    main()
