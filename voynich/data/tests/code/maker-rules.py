"""Score fresh books from maker-try.py on the earlier 27 comparisons.

    python tools/maker-rules.py sources/corpora SCRATCH
"""
import csv
from concurrent.futures import ProcessPoolExecutor
import importlib
from pathlib import Path
import statistics
import sys
from unittest.mock import patch

trial = importlib.import_module("maker-try")
d = importlib.import_module("drift-tune")


def measure(path):
    return d.measure((path, 0))


def main():
    root = trial.root
    folder = Path(sys.argv[2]).resolve()
    with (root/"meaning/maker-try.tsv").open(encoding="utf8") as f:
        jobs = [(row["version"], int(row["seed"])) for row in csv.DictReader(f, delimiter="\t")
                if row["leaves"] == "Even leaves" and int(row["seed"])]
    paths = [folder/f"writer-{list(trial.options).index(name)}-{seed}.txt" for name, seed in jobs]
    assert len(paths)==24 and all(p.exists() for p in paths)
    use, _ = trial.maker.working()
    ref = {}
    for line in d.MID.T.R:
        key = line["page"]
        if key in use and (key=="fRos" or int(key[1:].split("r")[0].split("v")[0])%2==0):
            ref.setdefault(key, []).append(line["w"])
    for path in paths:
        assert set(trial.maker.made(path, use)) == set(ref)
    with patch.object(d, "half", return_value=list(ref.values())):
        target = measure(folder/"working.txt")
    assert set(target)==set(d.STEP) and len(d.STEP)==27
    with ProcessPoolExecutor(4) as pool:
        scores = list(pool.map(measure, paths))
    out = []
    for key, step in d.STEP.items():
        def one(items):
            return [statistics.mean(m[key] for m in items),
                    statistics.mean(min(((m[key]-target[key])/step)**2, 60) for m in items)]
        out.append([key, *[f"{x:.7f}" for x in (target[key], step, *one(scores[:12]), *one(scores[12:]))]])
    for indices in (slice(0, 12), slice(12, 24)):
        print(jobs[indices][0][0], statistics.mean(d.loss(m, target) for m in scores[indices]))
    print("closer", sum(float(row[6])<float(row[4]) for row in out))
    with (root/"meaning/maker-rules.tsv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("rule target step usual old_error changed new_error".split())
        writer.writerows(out)


if __name__ == "__main__":
    main()
