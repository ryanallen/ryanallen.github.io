"""Do two different instructions give the same visible repeats?

    python tools/stack-twins.py sources/corpora
"""
import csv
import random
import grid


def write(copy,slip,bodies,left):
    rows = []
    for i,(body,x) in enumerate(zip(bodies,left)):
        start = rows[-1][0] if copy and rows else "badced"
        if slip and i==4:
            start = start[:-1]+"f"
        rows.append((start,body,x))
    return rows


def count(rows):
    pairs = [(x,y) for (a,_,x),(b,_,y) in zip(rows,rows[1:]) if a==b]
    return [len(pairs),sum(x==y for x,y in pairs),sum(abs(x-y)<=.5 for x,y in pairs),
            sum(round(3*x)==round(3*y) for x,y in pairs)]


def main():
    rng = random.Random(189)
    totals = {}
    for j in range(100):
        bodies = [tuple("".join(rng.choices("abcdef",k=5)) for _ in range(7)) for _ in range(24)]
        wander = [0.]
        for i in range(23):
            wander.append(wander[-1]+rng.uniform(-.4,.4))
        for edge,left in (("Fixed",[0.]*24),("Drifting",wander),
                          ("Independent",[rng.uniform(0,2) for i in range(24)])):
            for slip in (False,True):
                rule,copy = [write(c,slip,bodies,left) for c in (False,True)]
                assert rule==copy if not slip else rule[:5]==copy[:5] and rule[5:]!=copy[5:]
                same = sum(a==b for a,b in zip(rule,copy))
                for name,page in (("Rule",rule),("Copy",copy)):
                    key = edge,"Yes" if slip else "No",name
                    vals = [len(page),same,*count(page)]
                    totals[key] = [a+b for a,b in zip(totals.get(key,[0]*len(vals)),vals)]
    rows = [[*k,*v] for k,v in totals.items()]
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/stack-twins.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("edge slip rule lines identical repeats tied half rounded".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
