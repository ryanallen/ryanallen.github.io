"""Test the page preference on new starts and against alternate readings."""
import csv
import importlib
from statistics import mean
import grid

trial = importlib.import_module("plant-favorites-here")
code = trial.code.replace("if(rule==='Both')","if(rule==='Both'||rule==='Random')")
assert "if(rule==='Random') for" in code


def rows():
    target = {s:trial.prior.measure(pages) for s,pages,*_ in trial.prior.ranks.prior.test.size.sample()}
    for r in trial.rows(code,("Usual","All","Both","Random"),range(790000,791600,100)):
        errs = [sum(abs(x-y) for x,y in zip(r[2:7],target[s][:5])) for s in ("IT","RF")]
        yield [*r,*[round(a,5) for a in errs]]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-favorites-test.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("rule trial one next seven eight rest common types repeat doubles shared singles pairs held coverage error other it rf".split())
        wr.writerows(data)
    print(*data[0])
    sub = {k:[r for r in data if r[0]==k] for k in ("Usual","All","Both","Random")}
    for k,v in sub.items():
        print(k,*[round(mean(col),3) for col in list(zip(*v))[2:]])
        print("Both wins",*[sum(abs(r[i]-data[0][i])<abs(u[i]-data[0][i]) for r,u in zip(sub["Both"],v))
                              if i<16 else sum(r[i]<u[i] for r,u in zip(sub["Both"],v))
                              for i in range(7,20)])
