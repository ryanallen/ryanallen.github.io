"""Compare the disputed ar or or with other endings on Yale 103v."""
import csv
import grid
import importlib
height = importlib.import_module("round-height")
readings = importlib.import_module("plant-readings")
p = "f103v"
assert p in height.eligible()
sites = height.triples.boxes.boxes({p})[p]
data = [d for _,_,d in readings.copies({k for k,i in sites})]
agreed = {k:v for k,v in sites.items() if all(d.get(k[0],[])[k[1]-1:k[1]]==[v[0]] for d in data)}
import random
targets = []
for end in ("ar","or"):
    keys = [k for k,v in agreed.items() if v[0].endswith(end)]
    targets += sorted(keys,key=lambda t:(abs(int(t[0].split(".")[1])-23),t))[:10]
targets += [("f103v.23",9),("f103v.23",10)]
assert len(set(targets))==22
order = targets+[("f103v.23",9),("f103v.23",10),("f103v.24",4)]
random.Random(721).shuffle(order)
def view(l,i):
    if (l,i)==("f103v.23",9):
        return 1935,1455
    if (l,i)==("f103v.23",10):
        return 2017,1455
    w,a,b,c = agreed[l,i]
    return b-105,int(c+0.5)-46

grades = "a off a a a o o a a a o o a o a unsure o o unsure o o a o a a".split()


def rows():
    seen = {}
    for n,((l,i),grade) in enumerate(zip(order,grades,strict=True),1):
        if l=="f103v.23" and i in (9,10):
            forms = [d[l][i-13] for d in data]
        else:
            forms = [d[l][i-1] for d in data]
        assert forms[::2]==forms[1::2]
        a,b,c = forms[::2]
        result = "Disputed"
        if a==b==c:
            result = "Off center" if grade=="off" else "Match" if grade==a[-2] else "Miss"
        if (l,i) in seen:
            assert seen[l,i]==grade
        yield [n,l,i,*view(l,i),a,b,c,grade,result,int((l,i) in seen)]
        seen[l,i] = grade


if __name__=="__main__":
    with (grid.ROOT/"meaning/star-rings.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("card line word x y zl it rf reading result repeat".split())
        for r in rows():
            wr.writerow(r)
            print(*r)
