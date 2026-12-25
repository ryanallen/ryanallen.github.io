"""Write both groups of books with only an isolated final s given double weight.

    python tools/end-write.py sources/corpora SCRATCH

Use the trials fixed in end-double.py and end-even.py.
"""
from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor
import csv
import grid
import importlib
from pathlib import Path
import re
from statistics import mean
import sys

double=importlib.import_module("end-double")
trial=double.trial


def main():
    folder=Path(sys.argv[2]).resolve()
    original=trial.node
    working=trial.maker.working()[0]
    rows=[]
    for odd,previous,seeds in ((1,"end-double",range(18400,18412)),(0,"end-even",range(29500,29512))):
        keys=[k for k in working if (86 if k=="fRos" else int(re.match(r"f(\d+)",k)[1]))%2==odd]
        slots={r["locus"]:ws[-1] for r in grid.read_voynich() if r["page"] in keys and r["unit"]=="P"
               and not r["sequence"] and r["hand"]=="1" and r["section"]=="H" and not r["end"]
               and len(ws:=grid.words_of(r["body"],False))>1}
        prior=list(grid.read_tsv(grid.ROOT/f"meaning/{previous}.tsv"))
        target=double.summary(slots.values())
        assert list(map(int,list(prior[0].values())[2:6]))==target
        goal=double.spread.original(folder,odd)
        trial.node=original
        double.instrument(folder,{l.partition(".")[0] for l in slots})
        script=(folder/"end-double.mjs").read_text(encoding="utf8")
        assert script.count("c[j].length===1")==1
        path=folder/"end-write.mjs"
        path.write_text(script.replace("c[j].length===1","c[j]==='s'"),encoding="utf8")
        trial.node=trial.node.replace("end-double.mjs","end-write.mjs")
        jobs=[(keys,"Double",s,folder/f"end-s-only-{s}.txt") for s in seeds]
        with ThreadPoolExecutor(3) as pool:
            for _ in pool.map(trial.make,jobs):
                pass
        part=[]
        label="Odd" if odd else "Even"
        with ProcessPoolExecutor(3) as pool:
            for job,values in zip(jobs,pool.map(double.d.measure,[(j[-1],odd) for j in jobs])):
                _,_,seed,out=job
                for r in prior[1:]:
                    if int(r["seed"])==seed:
                        part.append([label,seed,r["setting"],int(r["lines"]),int(r["single"]),int(r["s"]),int(r["r"]),float(r["loss"])])
                part.append([label,seed,"Just s",*double.collect(out,keys,slots),round(double.d.loss(values,goal),6)])
        assert len(part)==36
        print(label,target,flush=True)
        for tag in ("Usual","Double","Just s"):
            print(tag,[round(mean(r[i] for r in part if r[2]==tag),4) for i in range(4,8)],flush=True)
        for j in (0,1):
            block=[]
            for i,t in enumerate([*target[1:],0],4):
                diff=[abs(r[i]-t)-abs(p[i]-t) for r,p in zip(part[j::3],part[2::3])]
                block.append((sum(v>0 for v in diff),sum(v<0 for v in diff)))
            print(j,block,flush=True)
        rows.extend(part)
    with (grid.ROOT/"meaning/end-write.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("leaves seed setting lines single s r loss".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
