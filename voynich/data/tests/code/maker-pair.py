"""Write matched fakes, keeping A unchanged and counting what B actually copies.

    python tools/maker-pair.py sources/corpora SCRATCH

The four made-up books for each number stay in SCRATCH. The counts include
only calls to copyWord, even when the writer goes on to edit the word.
"""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import json
from pathlib import Path
import statistics as st
import sys

split = importlib.import_module("maker-split")
trial = split.trial
options = {"Usual B":{}, "No single word copies":{"off":True},
           "Favor the line above":{"favor":"B"}, "Another usual B":{"fresh":True}}
trial.options.update({name:dict(split=True,**settings) for name,settings in options.items()})
trial.node = trial.node.replace("params.seed+1000000","params.seed+(params.option.fresh?2000000:1000000)")
trial.node = trial.node.replace("let output='';",r"""
let output='';
const stats={calls:0, above:0, close:0, sizes:[]};
if (params.option.off) second.p.r_copy=0;
const copy=second.copyWord, pick=second.pick;
second.copyWord=function(l,i,ws,seen,li,...more) {
  stats.calls++;
  this.pick=function(list,weights) {
    const value=pick.call(this,list,weights);
    if(list===seen && value.li===li-1) {
      stats.above++;
      if(Math.abs(value.i-i)<=1)stats.close++;
    }
    return value;
  };
  try {return copy.call(this,l,i,ws,seen,li,...more);}
  finally {this.pick=pick;}
};
""").replace("const words=line.ws", "stats.sizes.push([line.locus,line.ws.length]); const words=line.ws")
trial.node += "\nfs.writeFileSync(params.out+'.json',JSON.stringify(stats));"


def batch(job):
    folder,seed,use = job
    a = {k for k in use if use[k]=="A"}
    b = [k for k in use if use[k]=="B"]
    results = []
    for j,name in enumerate(options):
        path = folder/f"pair-{seed}-{j}.txt"
        _,_,pages = trial.make((list(use),name,seed,path))
        stats = json.loads(Path(str(path)+".json").read_text(encoding="utf8"))
        assert 0<=stats["close"]<=stats["above"]<=stats["calls"]
        assert (stats["calls"]==0)==(j==1)
        left = [line for line in path.read_bytes().splitlines() if line[1:].split(b".")[0].decode() in a]
        if not j:
            reference,sizes = left,stats["sizes"]
            assert left and sizes
        assert left==reference and stats["sizes"]==sizes
        measured = trial.maker.measure(name,"B",[pages[k] for k in b])
        results.append([seed,name,stats["calls"],stats["above"],stats["close"],
                        measured[3],measured[4],measured[5],measured[8],measured[9]])
    return results


def main():
    folder = Path(sys.argv[2]).resolve()
    folder.mkdir(exist_ok=True,parents=True)
    use,_ = trial.maker.working()
    with ThreadPoolExecutor(3) as pool:
        data = list(pool.map(batch,[(folder,seed,use) for seed in range(18800,18824)]))
    for j,name in enumerate(options):
        print(name)
        for i in (2,3,4,8,9):
            values = [float(group[j][i]) for group in data]
            print(i,round(st.mean(values),4),round(st.stdev(values),4),
                  sum(float(g[j][i])>float(g[0][i]) for g in data))
    with (trial.root/"meaning/maker-pair.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("seed version calls above close lines repeats align rate share".split())
        for group in data:
            writer.writerows(group)


if __name__=="__main__":
    main()
