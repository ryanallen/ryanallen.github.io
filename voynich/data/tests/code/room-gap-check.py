"""Check the word against its spelling on a wider strip before reading the edges.

    python tools/room-gap-check.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from PIL import Image

eyes=importlib.import_module("room-gap-eyes")


def width(arr,l,r,y):
    strip=arr[y-21:y+22,l:r]
    dark,light=np.percentile(strip,[5,80])
    col=np.nonzero(strip<(light+dark)/2)[1]
    if light-dark<35 or len(col)<60 or np.ptp(col)<10:
        return None
    return np.percentile(col,98)-np.percentile(col,2)


def readings():
    guesses="121-310 106-285 134-307 144-334 164-302? 185-233 224-346? 155-283 153-309 142-293 195-251 130-272? 127-272? 150-292 150-285 173-228 142-282? 148-280 153-295 175-302 153-295 133-266 149-282 149-309 180-294 129-301 160-303 201-349? 158-302? 205-296 187-240 135-269? 158-271 134-286 166-275 130-315 145-270 130-280? 213-263 155-294 149-295 133-290 161-282 186-268? 215-269 123-299 184-339 153-281 129-314? 154-288 157-273 145-319? 132-305 117-315 160-281".split()
    old=[v for v in grid.read_tsv(grid.ROOT/"meaning/room-gap-eyes.tsv") if v["kind"]=="First"]
    cards=[v for v in eyes.deck() if v[1]=="First"]
    assert len(guesses)==len(cards)==len(old)==55
    for guess,(i,k,a,y,t),prev in zip(guesses,cards,old):
        file,x,cy,w,pos,auto,nine=t
        assert prev["file"]==file.stem and int(prev["item"])==i and int(prev["origin"])==a
        assert int(prev["y"])==y and prev["word"]==w
        j=int(prev["card"])
        l,r=map(int,guess.rstrip("?").split("-"))
        offset=-35 if j in (12,49) else 0
        with Image.open(file) as im:
            arr=np.asarray(im.convert("L"))
            base=width(arr,l+a,r+a,y)
            moved=width(arr,l+a,r+a,y+offset)
        choice="Unsure" if guess.endswith("?") else "Clear"
        yield [j,file.stem,w,pos,choice,l,r,offset,int(prev["width"]),r-l,auto,base,moved]


def main():
    cards=list(readings())
    out=[["View",*v]+["-"]*4 for v in cards]
    rng=np.random.default_rng(449)
    for v in cards:
        if v[7] or None in v or abs(v[9]-v[10])>40:
            print(*v)
    for rule in ("Clear","Same line","All"):
        data=defaultdict(list)
        for v in cards:
            if rule!="All" and (v[4]=="Unsure" or (rule=="Same line" and v[7])):
                continue
            if None not in v:
                data[v[1],v[2]].append(v)
        scores=[]
        for g in data.values():
            group=sorted(g,key=lambda x:x[3])
            if group[0][3]!="Full" or group[-1][3]!="Inside":
                continue
            assert group[1][3]=="Inside"
            sizes=np.log([v[8:] for v in group])
            idx=np.tile(np.arange(len(group)),(5001,1))
            idx[1:]=rng.permuted(idx[1:],axis=1)
            scores.append(sizes[idx[:,0]]-sizes[idx[:,1:]].mean(axis=1))
        for kind,d in zip(("First","Edges","Program","Band","Moved"),np.mean(scores,axis=0).T):
            row=[kind]+["-"]*4+[rule]+["-"]*8+[len(scores),100*np.expm1(d[0]),5000,sum(d[1:]<=d[0]+1e-9)]
            print(*row)
            out.append(row)
    with (grid.ROOT/"meaning/room-gap-check.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("kind card file word place choice left right offset first edges auto base moved n percent tries below".split())
        for row in out:
            w.writerow(["-" if x is None else round(float(x),6) if isinstance(x,float) else x for x in row])
    print(len(out))


if __name__=="__main__":
    main()
