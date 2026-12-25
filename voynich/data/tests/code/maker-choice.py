"""How far does choosing a good imitation on earlier tests carry over?

    python tools/maker-choice.py sources/corpora
"""
import csv
from pathlib import Path
from statistics import mean

folder = Path(__file__).resolve().parents[1]/"meaning"


def main():
    with (folder/"maker-split.tsv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f,delimiter="\t"))
    seeds = sorted(set(r["seed"] for r in rows))
    names = sorted(set(r["version"] for r in rows))
    assert len(seeds)==12 and len(names)==3
    lookup = {(r["seed"],r["version"]):[float(r[k]) for k in ("previous","repeats")] for r in rows}
    assert len(rows)==len(lookup)==36
    data = []
    for first,last in zip(seeds[::2],seeds[1::2]):
        choice = min(names,key=lambda k:lookup[first,k][0])
        for seed in (first,last):
            for name in names:
                data.append([first,seed,name,"Yes" if choice==name else "No",*lookup[seed,name]])
    for same in (True,False):
        part = [r for r in data if (r[0]==r[1])==same]
        for i in (4,5):
            print(same,i,mean(r[i] for r in part if r[3]=="Yes"),mean(r[i] for r in part),
                  sum(next(r[i] for r in part if r[1]==k and r[3]=="Yes")==min(lookup[k,n][i-4] for n in names)
                      for k in set(r[1] for r in part)))
    with (folder/"maker-choice.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("choose number version picked earlier repeats".split())
        writer.writerows(data)


if __name__=="__main__":
    main()
