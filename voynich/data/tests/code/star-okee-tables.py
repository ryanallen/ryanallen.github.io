"""Compare shared and exchanged letter tables in the same fake writer."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from statistics import mean

import grid

made = importlib.import_module("star-bath-fake")
variants = ("Usual","Shared","Exchanged","Row")
changes = """
for(const suffix of ['', '_end']){
  const tab=T['part'+suffix], same=T['lang'+suffix]['B'];
  const a='2 biological', b='3 stars';
  if(!same['e e'] || !tab[a]['e e'] || !tab[b]['e e']) throw Error("missing row");
  if(rule==='Shared')tab[a]=tab[b]=same;
  if(rule==='Exchanged')[tab[a],tab[b]]=[tab[b],tab[a]];
  if(rule==='Row')tab[a]['e e']=tab[b]['e e']=same['e e'];
}
"""


def rows():
    made.code = made.code.replace("const w=new Writer(T,seed);",changes+"const w=new Writer(T,seed);")
    trial,sheets,bath = made.context()
    source = [r for r in grid.read_tsv(grid.ROOT/"meaning/star-bath-fake.tsv") if r["rule"]!="Both"]
    assert len(source)==33
    def run(job):
        r,rule = job
        seed = int(r["seed"])
        values = made.report(trial(seed,rule),sheets,bath)
        if rule in ("Usual","Book"):
            assert list(map(str,values))==list(r.values())[2:]
        return [rule,seed,*values]
    yield run((source[0],"Book"))
    with ThreadPoolExecutor(2) as pool:
        yield from pool.map(run,[(r,rule) for r in source[1:] for rule in variants])


if __name__=="__main__":
    data = list(rows())
    ref = next(iter(grid.read_tsv(grid.ROOT/"meaning/star-bath-fake.tsv")))
    with (grid.ROOT/"meaning/star-okee-tables.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow(ref.keys())
        wr.writerows(data)
    print(len(data),data[0])
    for rule in variants:
        group = [r for r in data if r[0]==rule]
        print(rule,[round(mean(r[i] for r in group),4) for i in (3,4,5)],
              "positive",sum(r[3]>0 for r in group),"as high",sum(r[3]>=data[0][3] for r in group),
              "as low",sum(r[3]<=-data[0][3] for r in group),
              "okee",*[sum(r[-2]==v for r in group) for v in (-1,0,16)],
              "best",sum(r[-1]==8 for r in group))
