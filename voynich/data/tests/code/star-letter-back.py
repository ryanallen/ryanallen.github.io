"""Compare options that remember the letter before a pair of e signs."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from statistics import mean

import grid

choice = importlib.import_module("star-first-choice")
prior = importlib.import_module("star-before-ee")
code = choice.code.replace("rule==='Tall'?/[ktpf]e+dy$/.test(w):rule==='All' && w.endsWith('dy')",
                           "rule==='Both' && /[ktpf]e+d?y$/.test(w)").replace(
    "class Test extends Writer {","""class Test extends Writer {
  nextLetter(tab,a,b,g,style) {
    if(rule==='Earlier' && a==='e' && b==='e' && ['k','t','p','f'].includes(g[g.length-3]))
      return super.nextLetter(tab,a,b,g,{...style,dy:style.dy+Math.log(1.5)});
    return super.nextLetter(tab,a,b,g,style);
  }""")
assert "rule==='Both'" in code and "rule==='Earlier'" in code


def rows():
    sheets,trial = choice.last.borrow.context(code)
    target = choice.scores(trial(("Book",0)),sheets)
    def run(job):
        pages = trial(job)
        vals = choice.scores(pages,sheets)
        err = [abs(x-y) for x,y in zip(vals,target,strict=True)]
        lines = [a for p in sorted(sheets) for _,_,a in pages[p]]
        checks = []
        for drop in (False,True):
            n,d,x,m,e,y,k,avg,chance = prior.measure(lines,drop)
            checks.extend([x,y,round(x-y,6),round(d-avg,6)])
        return [*job,*vals,sum(err[11:17]),sum(err[13:17]),*checks]
    yield run(("Book",0))
    with ThreadPoolExecutor(2) as pool:
        yield from pool.map(run,[(r,684000+100*j) for j in range(16) for r in ("Usual","Both","Earlier")])


if __name__=="__main__":
    data = list(rows())
    ref = list(grid.read_tsv(grid.ROOT/"meaning/star-first-choice.tsv"))
    for r in [data[0],*data[1::3]]:
        original = next(t for t in ref if t["rule"]==r[0] and int(t["seed"])==r[1])
        assert list(map(str,r[:23]))==list(original.values())
    with (grid.ROOT/"meaning/star-letter-back.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow([*ref[0].keys(),*"tall plain diff bonus tallomit plainomit gap excess".split()])
        wr.writerows(data)
    print(len(data),data[0])
    for rule in ("Usual","Both","Earlier"):
        block = [r for r in data if r[0]==rule]
        print(rule,[round(mean(r[i] for r in block),3) for i in range(2,len(data[0]))])
        print("Error",[round(mean(abs(r[i]-data[0][i]) for r in block),3) for i in range(2,len(data[0]))])
