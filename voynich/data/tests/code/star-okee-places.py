"""Check the two word locations from both ends of each disputed line."""
from collections import Counter
import csv
import importlib
import re

import grid

prior = importlib.import_module("star-okee-neighbors")
pair = prior.pair


def slots(line):
    pieces = [tuple(re.findall(r"@[0-9]{3}|.",w)) for w in line]
    text = sum(pieces,())
    by = {}
    i = 0
    for j,w in enumerate(pieces):
        by[j] = (i,len(text)-i-len(w),len(w))
        i += len(w)
    return text,by


def candidate(a,b,d):
    text,base = slots(a)
    _,second = slots(b)
    ref,third = slots(d)
    for i,w in enumerate(a):
        if w not in pair:
            continue
        left,right,n = base[i]
        found = []
        for end in (0,1):
            if any(x[end]==base[i][end] and b[j]==w for j,x in second.items()):
                found.extend((j,end) for j,x in third.items() if x[end]==base[i][end] and x[2]==n)
        js = {j for j,_ in found}
        if len(js)!=1:
            yield i,w,"-",0,"Open",0,0
            continue
        j, = js
        start = third[j][0]
        before = int(left>=3 and start>=3 and text[left-3:left]==ref[start-3:start])
        after = int(right>=3 and third[j][1]>=3 and text[left+n:left+n+3]==ref[start+n:start+n+3])
        yield i,w,d[j],j+1,("Both" if len(found)==2 else ("Left" if found[0][1]==0 else "Right")),before,after


def extras(line):
    text,by = slots(line)
    exact = {(l,l+n) for i,(l,_,n) in by.items() if line[i] in pair}
    breaks = {l for l,_,_ in by.values()}
    cross = inside = 0
    for hit in re.finditer("okeedy|okeey","".join(x if len(x)==1 else "#" for x in text)):
        if hit.span() in exact:
            continue
        if any(hit.start()<k<hit.end() for k in breaks):
            cross += 1
        else:
            inside += 1
    return cross,inside


def rows():
    names,c = prior.sample()
    for l in sorted(names):
        a,b,d = [c[k].get(l,[]) for k in ("ZL","IT","RF")]
        x,y,z = [prior.hits(w,"Alone") for w in (a,b,d)]
        if x!=y or sum(x)==0 or x==z:
            continue
        used = set()
        for i,w,other,j,how,left,right in candidate(a,b,d):
            if j:
                assert j not in used
                used.add(j)
            yield [names[l],l,i+1,w,j,other,how,left,right,*extras(d)]


if __name__=="__main__":
    data = list(rows())
    assert len(data)==41 and len({r[1] for r in data})==31
    with (grid.ROOT/"meaning/star-okee-places.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("sheet line place word position form side before after across inside".split())
        wr.writerows(data)
    print(len(data),Counter(r[6] for r in data),Counter(r[5] for r in data))
    print("matched",sum(r[3]==r[5] for r in data),"neighbors",sum(bool(r[7] or r[8]) for r in data))
    print("numbered",sum("@" in r[5] for r in data))
    for r in data:
        if r[6]!="Both" or not (r[7] or r[8]):
            print(*r)
    names,c = prior.sample()
    selected = {r[1] for r in data}
    for tag,lines in [("Selected",selected),("None",[l for l in names if all(l in d and not sum(prior.hits(d[l],"Alone")) for d in c.values())])]:
        print(tag,len(lines),Counter(extras(c["RF"][l]) for l in lines))
