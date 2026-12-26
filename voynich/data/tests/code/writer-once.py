"""Compare remembering one earlier word in a fake with a separate fake as memory."""
from concurrent.futures import ThreadPoolExecutor
import csv
import grid
import importlib
import json
import numpy as np
import subprocess

other = importlib.import_module("writer-other")
mid = other.mid
fav = other.fav

node = r"""
import fs from 'node:fs';
const {T,seed,scale,wrong}=JSON.parse(fs.readFileSync(0,'utf8'));
let code=fs.readFileSync('web/site/fake.js','utf8');
const insert='let w = this.remember(ws);';
if(code.split(insert).length!==2)throw Error('Wrong insertion point');
code=code.replace(insert,`
if(this.bonus){
 const before=this.unrelated ? this.unrelated.slice(0,seen.length) : seen.map(s=>s.w);
 const n=new Map();
 for(const v of before)n.set(v,(n.get(v)||0)+1);
 this.single=n;
 this.prev=before.at(-1);
}
`+insert);
const {Writer}=await import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'));
function make(number,warm=false){
 const w=new Writer(T,number);
 if(warm)w.below(T.pages.length-2);
 const fake=wrong?new Writer(T,number+836147):null;
 const like=w.like, invent=w.inventWord;
 w.bonus=scale>1;
 w.like=function(v){
   const bonus=this.choosing && v!==this.prev && this.single.get(v)===1;
   return like.call(this,v)*(bonus?scale:1);
 };
 w.inventWord=function(...args){
   this.choosing=this.bonus;
   try {return invent.apply(this,args);}
   finally{this.choosing=false;}
 };
 return at=>{
   if(fake)w.unrelated=fake.page(at).flatMap(l=>l.ws);
   return w.page(at).flatMap(l=>l.ws);
 };
}
const out={};
if(T.targets){
 for(const i of T.targets){
  const page=make(seed+1000*i,true);
  page(i-2);page(i-1);out[T.pages[i][0]]=page(i);
 }
} else {
 const page=make(seed);
 T.pages.forEach(([key],i)=>{out[key]=page(i);});
}
process.stdout.write(JSON.stringify(out));
"""


def score(name,pages):
    if name=="Other":
        return other.scores(pages)[:6]
    return fav.measures(name,pages)[[0,1,3,4,5,7]]


def draw(job):
    name,t,seed,scale,wrong=job
    args=dict(T=t,seed=seed,scale=scale,wrong=wrong)
    raw=subprocess.run(["node","--no-warnings","--input-type=module","-e",node],
                       cwd=grid.ROOT,input=json.dumps(args).encode(),capture_output=True)
    if raw.returncode:
        raise RuntimeError(raw.stderr.decode()[-420:])
    pages=json.loads(raw.stdout)
    assert all(len(ws)==len(fav.base.words[p]) for p,ws in pages.items())
    return score(name,pages)


def rows():
    sets=mid.setup()
    t,indices=other.prepare()
    sets["Other"]=dict(t,targets=indices)
    with ThreadPoolExecutor(3) as pool:
        for i,(name,t) in enumerate(sets.items()):
            keys=[t["pages"][j][0] for j in t.get("targets",range(len(t["pages"])))]
            real=score(name,{p:fav.base.words[p] for p in keys})
            print(name,"Book",real.round(4),flush=True)
            yield [name,"Book",0,0,*real]
            opts=[(1,False),(2,False),(4,False)] if i==0 else [(1,False),(best,False),(best,True)]
            jobs=[(name,t,51400+100*i+j,s,w) for j in range(10 if i==0 else 20) for s,w in opts]
            means={q:[] for q in opts}
            for (_,_,seed,s,w),v in zip(jobs,pool.map(draw,jobs)):
                means[s,w].append(v)
                yield [name,"Usual" if s==1 else "Other page" if w else "Same page",seed,s,*v]
            for key,values in means.items():
                print(name,key,np.mean(values,axis=0).round(4),flush=True)
            if i==0:
                best=min([2,4],key=lambda k:abs(np.mean(means[k,False],axis=0)[0]-real[0]))
                print("Chosen",best,flush=True)


if __name__=="__main__":
    data=list(rows())
    with (grid.ROOT/"meaning/writer-once.tsv").open("w",encoding="utf8",newline="") as out:
        wr=csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("stage rule seed weight repeats shared types top same length".split())
        for row in data:
            wr.writerow(row[:4]+[round(float(x),6) for x in row[4:]])
