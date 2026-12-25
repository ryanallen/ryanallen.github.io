"""Trade t and k openings on their own pages, one per page and spelling.

    python tools/joins-both.py sources/corpora SCRATCH
"""
from collections import Counter,defaultdict
import csv
import grid
import random
from pathlib import Path
import sys
meta={r["page"]:(r["hand"],r["section"]) for r in grid.read_voynich() if r["hand"] in "12345" and r["hand"]}


def made(path):
    for line in path.read_text(encoding="utf8").splitlines():
        key=line[1:].partition(".")[0]
        if key in meta:
            yield from grid.read_page(key,line,{})


def openings(lines):
    by=defaultdict(list)
    for r in lines:
        if r["page"] in meta and r["unit"]=="P" and not r["sequence"]:
            by[r["page"]].append((r,grid.words_of(r["body"],False)))
    for p,page in sorted(by.items()):
        body=Counter(w for _,ws in page for w in ws[1:] if w.isalpha())
        for (a,x),(b,y) in zip(page,page[1:]):
            if not x or not y or a["end"] or b["start"]:
                continue
            w=y[0]
            if len(w)>1 and w[0] in "tk" and w.isalpha():
                yield p,w,body


def chance(sets):
    ways=Counter({0:1})
    seen=sum(v[0] for v in sets)
    for vals in sets:
        n=sum(vals)
        updated=Counter()
        for k,count in ways.items():
            updated[k]+=count*(len(vals)-n)
            updated[k+1]+=count*n
        ways=updated
    total=sum(ways.values())
    return [seen,round(sum(k*n for k,n in ways.items())/total,4),
            round(sum(n for k,n in ways.items() if k>=seen)/total,6)]


def test(name,data,rng=None):
    used=set()
    words=set()
    hits=defaultdict(list)
    count=Counter()
    for p,w,body in data:
        key=(*meta[p],w[0])
        if rng is not None:
            short=[v for v in body.elements() if len(v)==len(w)-1]
            if not short:
                continue
            w=w[0]+rng.choice(short)
        count[key]+=1
        choices=[v for v in body.elements() if v[0]==w[0] and len(v)==len(w)]
        if not choices or (key,p) in used or (key,w) in words:
            continue
        used.add((key,p))
        words.add((key,w))
        whole=[int(body[w]>0)]
        short=[int(body[w[1:]]>0)]
        for v in choices:
            body[v]-=1
            body[w]+=1
            whole.append(int(body[v]>0))
            short.append(int(body[v[1:]]>0))
            body[w]-=1
            body[v]+=1
        hits[key].append((whole,short))
    out=[]
    for key in sorted(count):
        trials=hits[key]
        scores=[*chance([a for a,b in trials]),*chance([b for a,b in trials])]
        both=sum(a[0] and b[0] for a,b in trials)
        out.append([name,*key,count[key],len(trials),*scores,both])
    return out


def main():
    data=list(openings(grid.read_voynich()))
    rows=test("ZL",data)+test("Add a tall sign",data,random.Random(251))
    folder=Path(sys.argv[2]).resolve()
    for i,r in enumerate(grid.read_tsv(grid.ROOT/"meaning/whole-books.tsv")):
        if i%4 in (0,3):
            path=folder/f"overlap-{r['seed']}-{i%4}.txt"
            title="Usual" if i%4==0 else "Another"
            rows.extend(test(title+" "+r["seed"],openings(made(path))))
    for r in rows:
        if r[0]=="ZL":
            print(*r)
    for name in ("ZL","Add a tall sign","Usual","Another"):
        for letter in "tk":
            s=[r for r in rows if r[0].startswith(name) and r[3]==letter]
            print(name,letter,[round(sum(r[j] for r in s),2) for j in (4,5,6,7,9,10,12)])
    with (grid.ROOT/"meaning/joins-both.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("text hand section letter starts used whole mean high short avg tail both".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
