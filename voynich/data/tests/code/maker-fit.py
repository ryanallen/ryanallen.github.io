"""Try favoring shorter words on crowded lines and longer words on sparse ones.

    python tools/maker-fit.py sources/corpora SCRATCH
"""
from concurrent.futures import ProcessPoolExecutor
import csv
import importlib
import json
from pathlib import Path
import re
import statistics as st
import sys
from unittest.mock import patch

trial = importlib.import_module("maker-try")
room = importlib.import_module("maker-room")
d = importlib.import_module("drift-tune")
NAMES = ["Usual","Small","Medium","Large"]
trial.options.update({n:{"strength":i*.08} for i,n in enumerate(NAMES)})
where = "  if(!keys.has(key))return;"
assert trial.node.count(where)==1
trial.node = trial.node.replace(where,where+r"""
  const rows=T.lines[i].filter(([n,ps,end,gaps])=>!end&&!gaps.length);
  const words=rows.reduce((s,[n])=>s+n,0);
  const mean=rows.reduce((s,[n])=>s+n*n,0)/(words||1);
  const sd=Math.sqrt(rows.reduce((s,[n])=>s+n*(n-mean)**2,0)/(words||1));
  w.inventWord=function(l,j,tab,A,style,firstLine,lean) {
    const dev=l.pe||l.gap.size||sd<1e-8?0:Math.max(-2,Math.min(2,(l.n-mean)/sd));
    return Writer.prototype.inventWord.call(this,l,j,tab,A,style,firstLine,lean-params.option.strength*dev);
  };
""")


def measure(book,layout):
    return [float(room.score([[book[k][l][0] for l in locs] for k,locs in g.items()],195,2)[3])
            for g in layout]


def test(args):
    path,odd,keys,version,seed,layout,groups,goal = args
    _,_,pages = trial.make((keys,version,seed,path))
    with path.open(encoding="utf8") as f:
        book = room.parse(f,keys)
    counts = trial.counts(pages,groups)
    repeat = st.mean(abs(x-y)/(.1*y if i%3==0 else 1) for i,(x,y) in enumerate(zip(counts,goal)))
    return measure(book,layout),repeat,d.measure((path,odd)) if not odd else {}


def compare(pool,folder,odd,names,seeds,data):
    use,real = trial.maker.working()
    ref,sets = room.source()
    keys = [k for k in use if (86 if k=="fRos" else int(re.match(r"f(\d+)",k)[1]))%2==odd]
    groups = {s:[k for k in keys if use[k]==s] for s in "AB"}
    goal = trial.counts(real,groups)
    tables = json.loads((trial.root/"web/site/data/fake-tables.json").read_text(encoding="utf8"))
    available = {row[4].partition(",")[0] for p,rows in zip(tables["pages"],tables["lines"])
                 if p[0] in keys for row in rows}
    layout = [{k:[l for l,(_,keep) in ref[k].items() if keep and l in available] for k in group if k in keys}
              for group in sets.values()]
    target = measure(ref,layout)
    earlier = {}
    if not odd:
        for line in d.MID.T.R:
            if line["page"] in keys:
                earlier.setdefault(line["page"],[]).append(line["w"])
        assert set(earlier)==set(keys)
        with patch.object(d,"half",return_value=list(earlier.values())):
            baseline = d.measure((folder/"working.txt",odd))
    jobs = [(folder/f"room-{NAMES.index(n)}-{seed}.txt",odd,keys,n,seed,layout,groups,goal)
            for n in names for seed in seeds]
    scores = {n:[] for n in names}
    print("Target",odd,target,flush=True)
    for job,(result,repeat,m) in zip(jobs,pool.map(test,jobs)):
        version,seed = job[3:5]
        diff = [abs(a-b) for a,b in zip(target,result)]
        loss = d.loss(m,baseline) if not odd else None
        scores[version].append([*diff,repeat,*([loss] if loss is not None else [])])
        data.append(["Odd leaves" if odd else "Even leaves",version,seed,*target,*result,
                     f"{st.mean(diff):.5f}",f"{repeat:.5f}",f"{loss:.5f}" if loss is not None else "Not scored"])
    for name,vals in scores.items():
        print(name,list(map(st.mean,zip(*vals))),flush=True)
    return min(names,key=lambda k:st.mean(x[0]+x[1] for x in scores[k]))


def main():
    folder = Path(sys.argv[2]).resolve()
    folder.mkdir(exist_ok=True,parents=True)
    out = []
    with ProcessPoolExecutor(4) as pool:
        pick = compare(pool,folder,1,NAMES,range(19500,19504),out)
        if pick!="Usual":
            compare(pool,folder,0,["Usual",pick],range(19600,19612),out)
    with (trial.root/"meaning/maker-fit.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("leaves version seed plant other fakeplant fakeother miss repeats earlier".split())
        writer.writerows(out)


if __name__=="__main__":
    main()
