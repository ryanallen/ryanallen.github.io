"""Which actual near-above choices produce an unchanged six-sign word?

    python tools/maker-kept.py sources/corpora SCRATCH

Run maker-pair.py first. Compare every generated book to that run.
"""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import json
from pathlib import Path
import sys

pair = importlib.import_module("maker-pair")
trial = pair.trial
trial.node = trial.node.replace("import {Writer}", "import {Writer,letters}")
trial.node = trial.node.replace("const stats={","let sources=[]; const stats={kept:0,long:0,lined:0,other:0,possible:0,")
trial.node = trial.node.replace("stats.close++;", """{
        stats.close++;
        sources.push([li,i,value.i,value.w]);
      }""")
where = "for(const line of w.page(i)) {"
assert trial.node.count(where)==1
trial.node = trial.node.replace(where,"""
  sources=[];
  const lines=w.page(i);
  const place=(ws,j)=>ws.slice(0,j).reduce((n,v)=>n+letters(v).length,0);
  for (const [line,next,prev,word] of sources) {
    const a=lines[line-1].ws, b=lines[line].ws;
    if(a[prev]!==word)throw Error('source changed');
    if(a.length>1) {
      stats.possible++;
      if(a[(prev+1)%a.length]===b[next])stats.other++;
    }
    if(word!==b[next])continue;
    stats.kept++;
    if(letters(word).length<6)continue;
    stats.long++;
    if(Math.abs(place(a,prev)-place(b,next))<=1)stats.lined++;
  }
  for(const line of lines) {
""")


def run(job):
    folder,keys,row,n = job
    seed = int(row["seed"])
    old = folder/f"pair-{seed}-{n}.txt"
    path = folder/f"kept-{seed}-{n}.txt"
    trial.make((keys,row["version"],seed,path))
    assert path.read_bytes()==old.read_bytes()
    stats = json.loads(Path(str(path)+".json").read_text(encoding="utf8"))
    assert stats["close"]==int(row["close"])
    return [seed,row["version"],*[stats[k] for k in ("close","kept","long","lined","possible","other")]]


def main():
    folder = Path(sys.argv[2]).resolve()
    use,_ = trial.maker.working()
    with (trial.root/"meaning/maker-pair.tsv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f,delimiter="\t"))
    jobs = [(folder,list(use),r,n%4) for n,r in enumerate(rows) if n%4 in (0,2)]
    with ThreadPoolExecutor(2) as pool:
        out = list(pool.map(run,jobs))
    for i in (0,1):
        print(out[i][1],[sum(col) for col in list(zip(*out[i::2]))[2:]])
    with (trial.root/"meaning/maker-kept.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("seed version choices same six aligned available next".split())
        writer.writerows(out)


if __name__=="__main__":
    main()
