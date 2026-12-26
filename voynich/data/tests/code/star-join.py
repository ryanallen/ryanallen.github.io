"""Record comparisons at the end of words on Yale 103r."""
import csv
import grid
import importlib
height = importlib.import_module("round-height")
readings = importlib.import_module("plant-readings")
p = "f103r"
assert p in height.eligible()
sites = height.triples.boxes.boxes({p})[p]
data = [d for _,_,d in readings.copies({k for k,i in sites})]
agreed = {k:v for k,v in sites.items() if all(d.get(k[0],[])[k[1]-1:k[1]]==[v[0]] for d in data)}
targets = [(l,i) for (l,i),v in agreed.items() if v[0].endswith(("chdy","chy")) or v[0]=="qokeedy" or (v[0]=="qokeey" and int(l.split(".")[1]) in (36,37))]
assert len(targets)==16
targets.append(("f103r.37",6))
import random
order = sorted(targets)+[("f103r.37",6),("f103r.37",5),("f103r.30",1)]
random.Random(719).shuffle(order)
def view(l,i):
    if (l,i)==("f103r.37",6):
        return 1580,2184
    w,a,b,c = agreed[l,i]
    return b-150,int(c+0.5)-41

grades = "ch ee ch ch ee ee ch unsure ee unsure ee ch ee ee ee ch ch ee unsure ee".split()


def rows():
    seen = {}
    for n,((l,i),grade) in enumerate(zip(order,grades,strict=True),1):
        a,b,c = [d[l][i-1] for d in data[::2]]
        result = "Disputed"
        if a==b==c:
            match = "ee" if a in ("qokeedy","qokeey") else "ch"
            result = "Unsure" if grade=="unsure" else "Match" if grade==match else "Miss"
        if (l,i) in seen:
            assert seen[l,i]==grade
        yield [n,l,i,*view(l,i),a,b,c,grade,result,int((l,i) in seen)]
        seen[l,i] = grade


if __name__=="__main__":
    with (grid.ROOT/"meaning/star-join.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("card line word x y zl it rf reading result repeat".split())
        for r in rows():
            wr.writerow(r)
            print(*r)
