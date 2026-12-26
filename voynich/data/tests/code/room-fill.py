"""Compare twelve right edges with four ways of filling a nonsense line.

    python tools/room-fill.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import random
import statistics as st

edge=importlib.import_module("room-edge")
ink=importlib.import_module("room-ink")
N=2000


def pretend(drift):
    rng=random.Random(323+drift)
    extra=random.Random(1323+drift)
    def choice():
        return sum(extra.choice((6,10,14)) for _ in range(1+sum(extra.randrange(2) for _ in range(7))))
    for i in range(N):
        caps,rows=edge.make(rng,drift)
        lines=defaultdict(list)
        for j,line in enumerate(rows[:12]):
            used=sum(map(sum,line))+10*(len(line)-1)
            edge_at=round(caps[j]*10)
            empty=edge_at-used
            assert 0<=empty<10+sum(rows[j+1][0])
            extras=[10+choice() for _ in range(4)]
            fit=max([0]+[w for w in extras if w<=empty])
            for rule,end in [("Carry",used),("Stretch by one",used+min(empty,10)),
                             ("Stretch all the way",edge_at),("One more word",used+fit)]:
                assert used<=end<=edge_at
                lines[rule].append(round(end*3/10)/3)
        for rule,ends in lines.items():
            yield rule,st.stdev(ends)


def measured():
    base=defaultdict(dict)
    scale={}
    for r in grid.read_tsv(grid.ROOT/"meaning/room-cluster.tsv"):
        p=r["page"]
        if r["line"]=="Test":
            continue
        base[p][r["line"]]=int(r["box"])
        scale[p]=float(r["sign"])
    assert len(base)==31
    named={r["page"]:r for r in grid.read_tsv(grid.ROOT/"meaning/room-steady.tsv") if r["phase"]=="Voynich"}
    assert set(named)<={r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    assert set(base)<=set(named)
    coord=ink.b.boxes(set(named))
    for p,r in named.items():
        ends,width=ink.rows(p,coord[p])
        if p in base:
            assert base[p]=={l:x for l,x,y in ends} and round(width,3)==scale[p]
            scale[p]=width
        spread=st.stdev(x for l,x,y in ends)/width
        assert round(spread,3)==float(r["spread"])
        yield "All boxes",p,0,"-",spread
    changes=defaultdict(dict)
    for phase,sources in [("Selected boxes",[]),("Ordinary ruler",["room-ruler","room-agree"]),
                          ("Include hardest",["room-hard"])]:
        for source in sources:
            for r in grid.read_tsv(grid.ROOT/f"meaning/{source}.tsv"):
                if r["page"]=="Drawn" or r["call"]=="Unclear" or r.get("kind","First")!="First":
                    continue
                p,l=r["page"],r["line"]
                assert l in base[p] and l not in changes[p]
                changes[p][l]=int(r["left"])+int(r["call"])
        for p,b in sorted(base.items()):
            assert len(b)==12 and named[p]["passed"]=="1"
            updated={**b,**changes[p]}
            value=st.stdev(updated.values())/scale[p]
            if not sources:
                assert round(value,3)==float(named[p]["spread"])
            yield phase,p,len(changes[p])," ".join(changes[p]) or "-",value


def main():
    cut=float(grid.read_tsv(grid.ROOT/"meaning/room-steady.tsv")[0]["cutoff"])
    assert cut==2.45
    data=list(measured())
    threshold=st.median(v for phase,p,n,used,v in data if phase=="Selected boxes")
    groups=defaultdict(list)
    rows=[]
    for phase,p,n,used,v in data:
        groups[phase,"-"].append(v)
        rows.append([phase,"-",p,n,used,1,int(v<=cut),round(v,5),"-","-",int(v<=threshold)])
    for drift in (0,2,5):
        for rule,value in pretend(drift):
            groups[rule,drift].append(value)
    for (phase,d),values in groups.items():
        passed=sorted(v for v in values if v<=cut)
        low=passed[:len(passed)//3]
        count=sum(v<=threshold for v in passed)
        rows.append([phase,d,"Together","-","-",len(values),len(passed),round(st.median(values),5),
                     round(st.median(passed),5) if passed else "-",
                     round(st.median(low),5) if low else "-",count])
        print(*rows[-1])
    print("Selected median",threshold)
    with (grid.ROOT/"meaning/room-fill.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("method shift page calls lines pages pass spread selected third tight".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
