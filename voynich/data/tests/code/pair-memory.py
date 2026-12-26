"""Keep earlier pages or earlier lines available when recalling a pair of words."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

pair = importlib.import_module("pair-order")
together = importlib.import_module("first-together")
warm = pair.warm
long = warm.long


def assess(words, starts, seed):
    repeat, _, _, _, _, hits, expected, *_ = pair.score(words, seed)
    _, length, large, once, again, local, n, same, _, check, _ = together.counts(words, starts)
    assert n == 4970 and repeat == check
    return [repeat, hits, expected, hits-expected, local, same, length, large, once, again]


def rows():
    tables, real, starts = long.layout()
    t, w, s = warm.subset(tables, "Plants", real, starts)
    yield ["Book","-",*assess(w,s,547)]
    code = warm.display_code(long.node)
    key = "new Writer(T,seed+index)"
    assert code.count(key)==1
    hook = "w.below(T.pages.length-2);"
    assert code.count(hook)==1

    def trial(args):
        seed, rule = args
        active = "new Writer(T,seed+index,{longStart:true,secondTurn:true%s})" % (",recall:0" if rule=="None" else "")
        program = code.replace(key,active)
        if rule=="Earlier pages":
            program = program.replace(hook, """
  const original = w.remember;
  w.remember = function(ws) {
    if (!ws.length) return original.call(this,ws);
    const k = ws[ws.length-1], all = this.after.get(k);
    if (!all) return original.call(this,ws);
    this.after.set(k,all.filter(row=>row.n!==this.pageNo));
    try { return original.call(this,ws); } finally { this.after.set(k,all); }
  };
""" + hook)
        words = warm.generate(t,seed,"Usual",w,program)
        return [rule,seed,*assess(words,s,seed)]

    assert t["settings"]["stay"]==0
    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial,[(547000+100*i,r) for i in range(12)
                                  for r in ("All","Earlier pages","None")])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT / "meaning/pair-memory.tsv").open("w",encoding="utf8",newline="") as out:
        wr = csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("rule seed repeat hits expected excess local same length long once again".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    scores = {}
    print(data[0])
    for rule in ("All","Earlier pages","None"):
        v = np.array([r[2:] for r in data if r[0]==rule])
        scores[rule] = abs(v-np.array(data[0][2:]))
        print(rule,v.mean(axis=0).round(3))
        print("closer than all", (scores[rule]<scores["All"]).sum(axis=0))
