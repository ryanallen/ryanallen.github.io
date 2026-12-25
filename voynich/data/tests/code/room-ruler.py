"""Compare estimates of line endings to calls on a separate pixel ruler.

    python tools/room-ruler.py sources/corpora

Show a 640 by 152 crop at the given left and top coordinates with a ruler
underneath. Take the rightmost stroke of the writing across the middle of
the crop. Leave it blank if obscured, cut off or unclear. Ignore page numbers.
"""
import csv
import grid
import importlib
import random
from statistics import median

m=importlib.import_module("room-cluster")
gb=m.slots.gb
calls=[None,357,321,414,370,328,370,429,None,398,445,417,None,408,370,378,354,384,467,411,335,326,385,484,258,551,468,460,438,355,339,502,600,406,462,448,317,357,463,345,442,331,None,401]


def sample():
    keys=m.ink.selected()&gb.allowed
    assert len(keys)==31
    coords=m.ink.b.boxes(keys)
    rng=random.Random(318)
    chosen=[]
    for k in sorted(keys):
        ends,width=m.ink.rows(k,coords[k])
        rail=round(median(x for l,x,y in ends))
        l,_,y=rng.choice([v for v in ends if v[0] not in m.marks.observations])
        chosen.append([k,l,rail-rng.randint(340,460),round(y)-76,"First"])
    deck=chosen+[[k,l,x+rng.choice((-57,53)),y,"Again"] for k,l,x,y,_ in rng.sample(chosen,6)]
    for i in range(7):
        deck.append(["Drawn",str(i+1),0,0,rng.randint(240,510) if i<5 else "Blank"])
    rng.shuffle(deck)
    return deck


def main():
    deck=sample()
    assert len(deck)==len(calls)
    raw={r["line"]:r for r in grid.read_tsv(grid.ROOT/"meaning/room-ink.tsv")}
    cl={r["line"]:r for r in grid.read_tsv(grid.ROOT/"meaning/room-cluster.tsv")}
    readings={}
    allrows=[]
    for i,((k,l,x,y,kind),answer) in enumerate(zip(deck,calls),1):
        values=["-"]*3
        if k=="Drawn":
            print("Drawing",kind,answer)
        elif answer is not None:
            observed=x+answer
            readings[l,kind]=observed
            values=[abs(observed-int(z)) if z!="Missing" else "Missing"
                    for z in (raw[l]["box"],raw[l]["dark"],cl[l]["found"])]
        allrows.append([i,k,l,x,y,kind,answer if answer is not None else "Unclear",*values])
    pairs=[abs(readings[l,"First"]-v) for (l,k),v in readings.items() if k=="Again" and (l,"First") in readings]
    print("Repeated",pairs)
    rows=[r for r in allrows if r[5]=="First" and r[6]!="Unclear"]
    print("Scored",len(rows))
    for j in range(7,10):
        errors=[r[j] for r in rows if r[j]!="Missing"]
        print(j,len(errors),median(errors),[sum(v<=limit for v in errors) for limit in (5,10,20,35)])
    with (grid.ROOT/"meaning/room-ruler.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("card page line left top kind call box dark group".split())
        w.writerows(allrows)
    print(len(allrows))


if __name__=="__main__":
    main()
