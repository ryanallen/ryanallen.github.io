"""Read off the left and right limits of the paired words on fittable scans.

    python tools/room-tape.py sources/corpora

The center of the fitted box lies near tick 180. Each window is 360
by 102 pixels of the Yale scan with both dimensions doubled for viewing.
"""
import csv
from collections import defaultdict
import grid
import importlib
import numpy as np
import random

views=importlib.import_module("room-views")


def sample():
    seen=set()
    words=[]
    for i,(kind,p,w,a,b) in enumerate(views.sample(),1):
        if p=="Drawn" or p in seen:
            continue
        seen.add(p)
        words.extend([(p,w,a,i),(p,w,b,i)])
    assert len(words)==52
    rng=random.Random(361)
    cards=words+rng.sample(words,8)+[("Drawn","test",(i,v),0)
                                    for i,v in enumerate((83,111,145,178))]
    rng.shuffle(cards)
    return [(c,rng.randint(-15,15)) for c in cards]


def pictures():
    cards=sample()
    coords=views.source.ink.b.boxes({p for (p,*_),s in cards if p!="Drawn"})
    data=[]
    for (p,w,key,i),shift in cards:
        if p=="Drawn":
            data.append(["",0,180+shift,key[1],w])
            continue
        assert p in views.gb.allowed
        path=views.gb.files[p]
        item=views.gb.manifest[int(path.name[:3])-1]
        assert item["label"]["none"]==[p[1:]] and path.name[4:]==p+".jpg"
        _,l,r,y=coords[p][key]
        data.append([path.as_uri(),item["width"],round((l+r)/2)-shift,round(y),w])
    return data


def main():
    marks="121-246 112-262 106-225 81-260 107-238 76-295 117-259 153-315 80-272 157-247 126-246 128-231 69-245 107-223 63-255 125-239 116-228 135-253 118-282 95-248 144-301 92-278 84-262 138-219 107-233 70-277 70-257 115-242 96-283 82-282 134-231 134-229 125-238 92-209 118-229 126-250 126-213 112-229 120-247 105-258 123-233 127-231 97-247 138-278 115-283 97-274 116-230 125-252 133-251 97-279 92-247 87-290 124-244 113-224 92-261 130-235 99-264 147-239 135-219 49-268 101-247 149-259 99-249 119-242".split()
    cards=sample()
    assert len(cards)==len(marks)==64
    seen={}
    pairs=defaultdict(dict)
    rows=[]
    coords=views.source.ink.b.boxes({p for (p,*_),s in cards if p!="Drawn"})
    meta={p:views.source.ink.rows(p,d) for p,d in coords.items()}
    for j,(((page,w,key,i),shift),grade) in enumerate(zip(cards,marks),1):
        a,b=map(int,grade.split("-"))
        width=b-a
        if page=="Drawn":
            rows.append([j,page,"-","-","-","-",shift,a,b,width,key[1],width-key[1],"-"])
            continue
        loc,k=key
        d=coords[page]
        ends,unit=meta[page]
        _,x,y,_=d[key]
        last=k==max(t for l,t in d if l==loc)
        label="Last" if last else "Inside"
        repeat=seen.get((page,key))
        if repeat is None:
            seen[page,key]=width
            pairs[page][label]=(i,width,y-x,unit)
        rows.append([j,page,w,loc,k,label,shift,a,b,width,y-x,width-(y-x),width-repeat if repeat else "-"])
    print("Drawn",[r[11] for r in rows if r[1]=="Drawn"])
    print("Repeated",[r[-1] for r in rows if r[-1]!="-"])
    assert len(pairs)==26 and all(len(v)==2 for v in pairs.values())
    rng=np.random.default_rng(361)
    for skip in [[],[7,11,12,27]]:
        group=[]
        for p,v in pairs.items():
            i,a,b,u=v["Last"]
            j,c,d,t=v["Inside"]
            assert i==j and u==t
            if i not in skip:
                group.append([a-c,b-d,(a-c)/u,(b-d)/u])
        x=np.array(group)
        print("Pairs",len(x),x.mean(axis=0),np.median(x,axis=0))
        signs=rng.choice([-1,1],size=(100000,len(x)))
        for y in [x[:,2],x[:,3],x[:,2]-x[:,3]]:
            sums=(signs*y).sum(axis=1)
            print("Average",y.mean(),"as low",int((sums<=y.sum()+1e-10).sum()),"as high",int((sums>=y.sum()-1e-10).sum()))
    with (grid.ROOT/"meaning/room-tape.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("card page word line number position offset left right width box difference repeat".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
