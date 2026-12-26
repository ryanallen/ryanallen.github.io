"""Try favoring moderately common words in made-up plant pages."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import json
import numpy as np
import subprocess
import grid

fav = importlib.import_module("writer-favorites")
base = fav.base
variants = ["Usual","Extra copies","Double","Double and retry","Fourfold","Fourfold and retry","Random"]
node = r"""
import fs from 'node:fs';
const {T,seed,version} = JSON.parse(fs.readFileSync(0,'utf8'));
let code = fs.readFileSync('web/site/fake.js','utf8');
const before = "if (firstLine && i > 0 && this.random() < p.p_pf)";
if(code.split(before).length!==2) throw Error('Unexpected writer');
code=code.replace(before,`
if (this.tryAgain && i > 0 && w === ws[i-1] && this.random() < .35)
  w = this.inventWord(l, i, tab, A, style, firstLine, lean);
` + before);
const {Writer}=await import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'));
const w = new Writer(T, seed);
const scale = version.startsWith('Double') ? 2 :
  (version.startsWith('Fourfold') || version==='Random') ? 4 : 1;
w.tryAgain=version.endsWith('retry');
const counts = {...T.words};
if (version==='Random' || version==='Double random') {
  const r=new Writer(T,seed+130000), keys=Object.keys(counts);
  for(let i=keys.length-1;i>0;--i){
    let j=r.below(i+1);
    const a=keys[i], b=keys[j];
    [counts[a],counts[b]]=[counts[b],counts[a]];
  }
}
const like=w.like;
w.like=function(word){
  const n=counts[word] || 0;
  return like.call(this,word) * (n>=20 && n<=250 ? scale : 1);
};
if(version==='Extra copies'){
  const fresh=w.freshPage;
  w.p.r_copy*=2;
  w.freshPage=function(info,n){this.mood-=.12; return fresh.call(this,info,n);};
}
const out={};
T.pages.forEach(([key],at)=>{out[key]=w.page(at).flatMap(line=>line.ws);});
process.stdout.write(JSON.stringify(out));
"""


def draw(job):
    name,t,seed,rule=job
    opts=dict(T=t,seed=seed,version=rule)
    raw=subprocess.run(["node","--no-warnings","--input-type=module","-e",node],
                       cwd=grid.ROOT,input=json.dumps(opts).encode(),capture_output=True)
    if raw.returncode:
        raise RuntimeError(raw.stderr.decode()[-350:])
    pages=json.loads(raw.stdout)
    assert all(len(ws)==len(base.words[p]) for p,ws in pages.items())
    return fav.measures(name,pages)


def distance(x,y):
    use=[0,1,3,4,5,7]
    return np.sum(abs(x[use]/y[use]-1))


def setup():
    settings=dict(fav.tables())["Plant 1"]
    result={}
    for i,name in enumerate(["Choose","Check"]):
        group=fav.groups[name]=fav.groups["Plant 1"][i::2]
        keys={p for ps in group for p in ps}
        take=[j for j,info in enumerate(settings["pages"]) if info[0] in keys]
        assert len(take)==len(keys)==4*len(group)
        result[name]=dict(settings,**{k:[settings[k][j] for j in take] for k in ["pages","lines"]})
    assert not set(map(tuple,fav.groups["Choose"])) & set(map(tuple,fav.groups["Check"]))
    return result


def rows():
    tables=setup()
    with ThreadPoolExecutor(3) as pool:
        for name in ("Choose","Check"):
            real=fav.measures(name,base.words)
            print(name,"Book",real.round(4),flush=True)
            yield [name,"Book",0,*real,0]
            seeds=range(51100,51110) if name=="Choose" else range(51110,51130)
            opts=variants if name=="Choose" else ["Usual",winner,"Random","Extra copies","Double random"]
            jobs=[(name,tables[name],seed,rule) for seed in seeds for rule in opts]
            values={r:[] for r in opts}
            for (_,_,seed,rule),m in zip(jobs,pool.map(draw,jobs)):
                values[rule].append(m)
                yield [name,rule,seed,*m,distance(m,real)]
            errors={}
            for rule in opts:
                avg=np.mean(values[rule],axis=0)
                errors[rule]=distance(avg,real)
                print(name,rule,avg.round(3),round(errors[rule],3),flush=True)
            if name=="Choose":
                winner=min(variants[2:6],key=errors.get)
                print("Chosen",winner,flush=True)


if __name__=="__main__":
    data=list(rows())
    with (grid.ROOT/"meaning/writer-middle.tsv").open("w",encoding="utf8",newline="") as out:
        wr=csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("stage rule seed repeats shared lead types top same chance length error".split())
        for row in data:
            wr.writerow(row[:3]+[round(float(x),6) for x in row[3:]])
