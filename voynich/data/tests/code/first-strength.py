"""Compare the strength of a second turn on invented plant pages."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib

import grid
import numpy as np

warm = importlib.import_module("first-warm")
long = warm.long


counts = importlib.import_module("first-together").counts


def rows():
    tables, real, starts = long.layout()
    t, w, s = warm.subset(tables, "Plants", real, starts)
    assert len(s) == 141 and len(t["pages"]) == 80
    yield ["Book", "-", *counts(w, s)]
    code = warm.display_code(long.node)
    key = "new Writer(T,seed+index)"
    assert code.count(key) == 1
    variants = {"Off": 0, "Equal": 1, "Three": 3, "Four": 4}

    def run(pair):
        seed, rule = pair
        weight = variants[rule]
        active = "new Writer(T,seed+index,{longStart:true,secondTurn:%d})" % bool(weight)
        insert = """
const orig = Writer.prototype.newWord.toString();
const needle = 'second ? 4 : 1';
if (orig.split(needle).length !== 2) throw Error('unexpected writer');
Writer.prototype.newWord = Function('return ({'+orig.replace(needle,'second ? %d : 1')+'}).newWord')();
""" % weight
        js = code.replace("let changes = 0;", insert+"let changes = 0;").replace(key, active)
        words = warm.generate(t, seed, "Usual", w, js)
        return [rule, seed, *counts(words, s)]

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(run, [(545000+i*100, rule) for i in range(12) for rule in variants])


if __name__ == "__main__":
    test = {("a","l",0):"ca", ("a","l",1):"ca", ("a","l",2):"ca",
            ("a","l",4):"ca", ("b","l",0):"ca", ("b","l",1):"ca", ("b","m",0):"ba"}
    assert counts(test, {("a","l",0),("b","l",0)})[-5:-1] == [3,3,100,1]
    data = list(rows())
    with (grid.ROOT / "meaning/first-strength.tsv").open("w", encoding="utf8", newline="") as out:
        wr = csv.writer(out, delimiter="\t", lineterminator="\n")
        wr.writerow("rule seed starts length long once again local pairs same samepct repeat repeatpct".split())
        for row in data:
            wr.writerow([round(float(v), 5) if isinstance(v, float) else v for v in row])
    print(data[0])
    scores = {}
    for rule in ("Off", "Equal", "Three", "Four"):
        v = np.array([r[2:] for r in data if r[0] == rule])
        print(rule, v.mean(axis=0).round(3))
        scores[rule] = abs(v - np.array(data[0][2:]))
    for base in ("Off", "Equal", "Four"):
        print(base, (scores["Three"] < scores[base]).sum(axis=0))
