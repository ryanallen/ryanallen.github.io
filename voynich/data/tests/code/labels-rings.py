"""Compare ring centers selected by distance and by the right edge.

    python tools/labels-rings.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
from itertools import product
import numpy as np
from PIL import Image

holes=importlib.import_module("labels-holes")
edges=importlib.import_module("labels-edges")
auto=holes.auto
cards=auto.cards


def guesses(orig,sample):
    pos={(p,l,j):(x+10,y+7) for k,p,l,j,w,x,y in orig}
    paths=auto.paths(orig)
    boxes=cards.boxes.boxes(paths)
    data=defaultdict(list)
    for row in sample:
        data[row[1]].append(row)
    words={}
    for p,rows in data.items():
        with Image.open(paths[p]) as im:
            arr=np.asarray(im.convert("L"))
        for k,p,l,j,w,x,y in rows:
            a,b=pos[p,l,j]
            word,left,right,h=boxes[p][l,j]
            assert w==word
            strip=arr[b-37:b+24,left:right]
            cut=np.percentile(strip,[10,90]).mean()
            end=left+np.percentile(np.nonzero(strip<cut)[1],98)
            patch=arr[b-48:b+49,a-60:a+61].copy()
            assert patch.shape==(97,121)
            words[k,w[1]]=(p,x-a,y-b,end-a,patch)
    for (k,c),(p,x,y,r,patch) in words.items():
        partner=words[k,"o" if c=="a" else "a"][3]
        xx,yy=np.median([(u-t,v) for q,u,v,t,_ in words.values() if q!=p],axis=0)
        yield k,c,x,y,patch,{"Original":(0,0),"Right":(round(r+xx),round(yy)),
                             "Partner":(round(partner+xx),round(yy))}


def pictures(x,y,patch,rng):
    rx,ry=rng.integers(9,15,2)
    v,u=np.mgrid[-48:49,-60:61]
    u-=x
    v-=y
    def ring(h):
        return ((h/rx)**2+(v/ry)**2<=1)&((h/(rx-4))**2+(v/(ry-4))**2>=1)
    middle=ring(u)
    row=middle|ring(u+34)|ring(u-34)
    for name,mask in [("One",middle),("Three",row),("Open top",row&~((abs(u)<=2)&(v<0))),
                      ("Open right",row&~((abs(v)<=2)&(u>=0)&(u<=rx)))]:
        yield name,np.where(mask,0,255)
    yield "Ink",patch


def scores(sample,rng):
    results=defaultdict(dict)
    for k,c,x,y,patch,methods in sample:
        for case,im in pictures(x,y,patch,rng):
            found=holes.holes(im[8:-8])
            for method,(a,b) in methods.items():
                if not found:
                    choice=("Missing",None,None)
                else:
                    _,u,v=min(found,key=lambda t:(t[1]-a)**2+(t[2]-b)**2)
                    close=max(abs(u-x),abs(v-y))<=5
                    if case!="Ink" and abs(u-x)>17:
                        status="Neighbor"
                    elif close:
                        status="Close"
                    else:
                        status="Far"
                    choice=(status,*holes.move.tilts(im,60+u,48+v))
                results[case,method][k,c]=choice
    return results


def main():
    rng=np.random.default_rng(428)
    rows=[]
    for label,orig,marks in [("Earlier",cards.choose(),list(dict.fromkeys(cards.deck()))),
                             ("Fresh",auto.fresh(),holes.move.center.fresh())]:
        data=scores(guesses(orig,marks),rng)
        for (case,method),out in data.items():
            keys=sorted(set(k for k,c in out))
            counts=[sum(t[0]==name for t in out.values()) for name in ("Missing","Close","Far","Neighbor")]
            for j,which in enumerate(("Center","Five heights"),1):
                pairs=[(out[k,"a"][j],out[k,"o"][j]) for k in keys]
                v=np.array([a-b for a,b in pairs if a is not None and b is not None])
                totals=np.array(list(product([-1,1],repeat=len(v))))@v
                row=[label,case,method,len(out),*counts,which,len(v),sum(v>0),sum(v==0),
                     round(float(v.mean()),6) if len(v) else "-",len(totals),
                     sum(totals>=v.sum()-1e-9),sum(abs(totals)>=abs(v.sum())-1e-9)]
                if not len(v):
                    row[-3:]=["-"]*3
                if case=="Ink":
                    row[7]="-"
                if j==2:
                    print(*row)
                rows.append(row)
    with (grid.ROOT/"meaning/labels-rings.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("sample case method total none close far neighbor measure pairs plus ties diff swaps above either".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
