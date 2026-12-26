"""Combine the earlier favorites with the four plant options in the download."""
import csv
import importlib
from statistics import mean
import grid

check = importlib.import_module("plant-favorite-check")
prior = check.prior
edge = prior.edge
options = "{longStart:true,secondTurn:true,earlierPairs:true,sheetWords:true}"
code = check.code.replace("new Trial(T,seed)","new Trial(T,seed,"+options+")").replace(
    "(rule!=='Skip' || w!==this.before)",
    """w!==this.previous && this.previousPlant?.get(w)!==1 &&
        (rule==='Combine' || this.once?.get(w)!==1)""")
base = edge.made.code.replace("new Writer(T,seed)","new Writer(T,seed,"+options+")")


def rows():
    t,w,names,plants = edge.layout()
    _,labels = edge.groups(names,plants)
    real = edge.words(w,labels)
    target = prior.measure(real)
    def row(rule,seed,pages):
        r = prior.measure(pages)
        err = sum(abs(u-v) for u,v in zip(r[:5],target[:5]))
        return [rule,seed,*[round(a,6) for a in [*r,err,*check.transfer(pages,names)]]]
    yield row("Book",0,real)
    for seed in range(785000,786200,100):
        for rule in ("Usual","Separate","Combine"):
            out = edge.warm.generate(t,seed,rule,w,code)
            if seed==785000 and rule=="Usual":
                assert out==edge.warm.generate(t,seed,"Usual",w,base)
            pages = edge.words(out,labels)
            assert list(map(len,real.values()))==list(map(len,pages.values()))
            yield row(rule,seed,pages)


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-favorite-options.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule trial one next seven eight rest common types repeat doubles shared error held coverage".split())
        wr.writerows(data)
    usual = [r for r in data if r[0]=="Usual"]
    print(*data[0])
    for k in ("Usual","Separate","Combine"):
        sub = [r for r in data if r[0]==k]
        print(k,*[round(mean(col),3) for col in list(zip(*sub))[2:]])
        print("closer",*[sum(abs(r[i]-data[0][i])<abs(u[i]-data[0][i]) for r,u in zip(sub,usual))
                         for i in range(7,15)])
