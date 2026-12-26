"""Check each published repeated run on the named working lines in three readings."""
from collections import defaultdict
import csv
import random

import grid
import texts_all


def copies(names):
    pages = {name.split(".")[0] for name in names}
    if not pages<=texts_all.WORKING_PAGES:
        raise ValueError("Working pages only")
    folder = grid.ROOT/"sources/voynich-nu/data"
    def zl():
        for page in sorted(pages):
            yield from (grid.TEXT/(page+".txt")).read_text(encoding="utf8").splitlines()
    for key,lines in [("ZL",zl()),("IT",texts_all.working_lines(folder/"IT2a-n.txt",pages)),
                      ("RF",texts_all.working_lines(folder/"RF1b-e.txt",pages))]:
        data = {}
        for line in lines:
            name = line[1:].split(",",1)[0]
            if name not in names:
                continue
            rec = grid.read_page(name.split(".")[0],line,{})
            if rec and rec[0]["unit"]=="P":
                assert name not in data
                data[name] = rec[0]["body"]
        for split in (False,True):
            yield key,("Open" if split else "Closed"),{k:grid.words_of(v,split) for k,v in data.items()}


def starts(ws,run):
    return [i+1 for i in range(len(ws)-len(run)+1) if ws[i:i+len(run)]==run]


def rows():
    source = [r for r in grid.read_tsv(grid.ROOT/"meaning/plant-third-places.tsv") if r["source"]=="Book"]
    names = sorted({r["line"] for r in source})
    assert len(names)==11 and len(source)==12
    tagged = defaultdict(set)
    for r in source:
        tagged[r["line"]].update((int(r["word"])-1,int(r["word"])))
    for key,space,data in copies(names):
        if key=="ZL" and space=="Closed":
            ref = data
        pairs = {}
        for name in names:
            pairs[name] = [ref[name][i:i+2] for i in range(len(ref[name])-1) if i not in tagged[name]]
        rng = random.Random(663000)
        successes = [0]*len(source)
        for _ in range(999):
            shuffled = {}
            for name in names:
                line = list(data.get(name,[]))
                rng.shuffle(line)
                shuffled[name] = line
            for i,r in enumerate(source):
                run = [r["first"],r["second"],r["third"]]
                successes[i] += bool(starts(shuffled[r["line"]],run))
        for i,r in enumerate(source):
            name = r["line"]
            line = data.get(name,[])
            run = [r["first"],r["second"],r["third"]]
            places = starts(line,run)
            pos = int(r["word"])
            if key=="ZL" and space=="Closed":
                assert pos in places
            own = sum(bool(starts(line,u)) for u in (run[:2],run[1:]))
            others = pairs[name] if name!="f21r.12" or r["group"]=="2" else []
            matches = sum(bool(starts(line,u)) for u in others)
            yield [key,space,r["group"],name," ".join(run),pos,len(line),int(pos in places),
                   places[0] if places else 0,own,len(others),matches,successes[i]]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-readings.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces group line words position size exact found parts other hits mixed".split())
        wr.writerows(data)
    for j in range(0,len(data),12):
        a = data[j:j+12]
        print(a[0][:2],[sum(bool(r[i]) for r in a) for i in (6,7,8)],
              [sum(r[i] for r in a) for i in (9,10,11,12)],
              [k for k in range(1,7) if all(r[8] for r in a if int(r[2])==k)])
        for r in a:
            if not r[7]:
                print(*r)
