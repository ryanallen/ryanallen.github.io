"""Do the source boxes snap to a common right edge? What if a writer fills the line?

    python tools/room-rail.py sources/corpora
"""
from collections import Counter
import csv
import difflib
import importlib
import json
import random
from statistics import median

ink = importlib.import_module("room-ink")
edge = importlib.import_module("room-edge")
frame = importlib.import_module("stack-frame")
grid = ink.grid


def source(key,coord):
    ends,_ = ink.rows(key,coord)
    keep = {loc for loc,x,y in ends}
    words,boxes = json.loads((frame.base/f"{key}.js").read_text(encoding="utf8"))
    raw = (grid.TEXT/(key+".txt")).read_text(encoding="utf8")
    lines = {r["locus"]:grid.words_of(r["body"],False) for r in grid.read_page(key,raw,{}) if r["unit"]=="P"}
    ours = [(loc,j,word) for loc,line in lines.items() for j,word in enumerate(line,1)]
    match = difflib.SequenceMatcher(None,[w for loc,j,w in ours],[words[b[0]][0] for b in boxes],autojunk=False)
    src = {}
    for a,b,n in match.get_matching_blocks():
        for i in range(n):
            loc,j,word = ours[a+i]
            if loc not in keep or (loc,j) not in coord or word!=coord[loc,j][0]:
                continue
            src[loc,j] = boxes[b+i]
    last,prior,gaps,lengths = [],[],[],[]
    for loc in sorted(keep):
        n = len(lines[loc])
        if (loc,n) not in src or (loc,n-1) not in src:
            continue
        _,x,y,w,h = src[loc,n]
        _,px,py,pw,ph = src[loc,n-1]
        if abs(py+ph/2-y-h/2)>max(h,ph) or px>=x:
            continue
        last.append(x+w)
        prior.append(px+pw)
        gaps.append(x-px-pw)
        lengths.append(w)
    most = lambda arr:max(Counter(arr).values(),default=0)
    return [key,len(last),len(set(last)),most(last),most(prior),len(set(lengths)),median(gaps) if gaps else "None"]


def control():
    rng = random.Random(207)
    out = []
    for change in (0,2,5):
        books = [edge.make(rng,change) for j in range(400)]
        for squeeze in (False,True):
            for known in (True,False):
                scores = []
                for caps,lines in books:
                    lengths = [sum(map(sum,v))/10+len(v)-1 for v in lines]
                    if squeeze:
                        lengths = caps
                    gaps = []
                    for i,x in enumerate(lengths[:-1]):
                        others = sorted(lengths[:i]+lengths[i+2:])
                        rail = caps[i] if known else others[int(.9*(len(others)-1))]
                        gaps.append(round(rail-x-1,8))
                    opening = [(sum(a)/10,sum(b)/10) for a,b,*_ in lines[1:]]
                    scores.append(edge.compare(gaps,opening))
                a,b,c,n = map(sum,zip(*scores))
                out.append([change,"Even edge" if squeeze else "Leave space",
                            "Known" if known else "Estimated",n,a,b,f"{100*(a-b-c)/n:.4f}"])
    return out


def main():
    keys = ink.selected()
    coords = ink.b.boxes(keys)
    rows = [source(k,coords[k]) for k in sorted(keys)]
    print(len(rows),sum(r[1] for r in rows),min(r[1] for r in rows),max(r[3] for r in rows))
    print("single end",[r for r in rows if r[2]<=1])
    print("medians",[median(v) for v in list(zip(*rows))[1:]])
    checks = control()
    print(*checks,sep="\n")
    for name,header,data in (("room-rail","page lines distinct same prior widths gap",rows),
                             ("room-justify","change method edge pairs first second extra",checks)):
        with (grid.ROOT/f"meaning/{name}.tsv").open("w",encoding="utf8",newline="") as f:
            writer = csv.writer(f,delimiter="\t",lineterminator="\n")
            writer.writerow(header.split())
            writer.writerows(data)


if __name__=="__main__":
    main()
