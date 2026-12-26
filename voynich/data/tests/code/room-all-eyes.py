"""Read the remaining full endings and their inside copies on the same ruler.

    python tools/room-all-eyes.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
import random
import re

ends=importlib.import_module("room-gap-ends")
src=ends.src


def selected():
    valid=src.dots.pages()
    for p,arr,rows in src.voynich():
        file=valid[p][2]
        limit=np.percentile([row[-1][2] for row in rows],90)-.05
        pool=defaultdict(list)
        for row in rows:
            for j,box in enumerate(row[1:],1):
                w=box[0]
                if re.fullmatch("[a-zA-Z]+",w):
                    key="Inside" if j<len(row)-1 else "Full" if box[2]>=limit else "Short"
                    if key=="Short":
                        continue
                    x=round((box[1]+box[2])*arr.shape[1]/2)
                    y=round(box[3])
                    pool[w].append((file,x,y,w,key,round((box[2]-box[1])*arr.shape[1])))
        for word,g in pool.items():
            if {"Inside","Full"}=={t[4] for t in g}:
                yield g


def old():
    reviewed={int(r["card"]):r for r in grid.read_tsv(grid.ROOT/"meaning/room-gap-check.tsv")
              if r["kind"]=="View"}
    for r in grid.read_tsv(grid.ROOT/"meaning/room-gap-eyes.tsv"):
        if r["kind"]=="First":
            yield r,reviewed[int(r["card"])]


def split():
    groups=list(selected())
    items=[t for g in groups for t in g]
    prior={}
    for r,view in old():
        match,=[t for t in items if t[0].stem==r["file"] and t[2]==int(r["y"]) and
                t[3]==r["word"] and abs(t[1]-int(r["origin"])-220)<=12]
        prior[match]=(int(view["right"])-int(view["left"]),view["choice"])
    assert len(prior)==55 and sum(t[4]=="Full" for t in items)==48
    return groups,prior,[t for t in items if t not in prior]


def deck(items):
    rng=random.Random(453)
    ids=list(range(len(items)))
    order=[(j,"First") for j in ids]+[(j,"Repeat") for j in rng.sample(ids,10)]
    order.extend((i,"Drawn") for i in [76,99,134,169,201])
    rng.shuffle(order)
    for i,k in order:
        x=220+rng.randint(-12,12)
        if k=="Drawn":
            yield i,k,x-i//2,0,None
        else:
            t=items[i]
            yield i,k,t[1]-x,t[2],t


def pictures():
    groups,prior,items=split()
    return [[t[0].resolve().as_uri() if t else "",a,y,0 if t else i,str(j)+" "+(t[3] if t else "")]
            for j,(i,k,a,y,t) in enumerate(deck(items),1)]

def measure():
    groups,prior,items=split()
    guesses="159-277 202-255 230-287? 151-270? 201-263? 149-269 140-294 147-277 196-266? 151-303 161-280 167-291 189-280 142-286 187-351 201-349? 154-288 189-250 158-291 175-282 147-302 148-292 170-290 155-251 134-284 172-298 156-282 255-308? 180-304 136-315 178-288? 192-249 145-296 151-296 174-323? 132-282 192-247? 177-287 167-264 178-283 187-249 161-282 165-272 178-264 171-312? 154-303 141-275 179-261 143-289 87-311? 181-257 184-322 137-298 171-237 157-282 145-283 163-300 169-270 169-237 153-273 123-289 197-270? 147-303 171-295 151-315 130-284 173-255 198-331 158-278 143-274 148-298 131-270? 168-282 131-288? 146-274 173-328 162-286? 148-317 125-281 159-293 125-326 139-260 133-279 197-249 218-305? 186-320 105-326? 187-270 178-270 174-232 166-294 149-296 143-273 172-327 175-271 162-293 111-268 180-283? 158-263 181-280".split()
    cards=list(deck(items))
    assert len(guesses)==len(cards)==100
    new={}
    rows=[]
    errors=[]
    for j,((i,k,a,y,t),guess) in enumerate(zip(cards,guesses),1):
        l,r=map(int,guess.rstrip("?").split("-"))
        if k=="First":
            new[t]=(r-l,"Unsure" if guess.endswith("?") else "Clear")
    for j,((i,k,a,y,t),guess) in enumerate(zip(cards,guesses),1):
        l,r=map(int,guess.rstrip("?").split("-"))
        choice="Unsure" if guess.endswith("?") else "Clear"
        if t:
            file,x,cy,w,place,box=t
            delta=r-l-new[t][0] if k=="Repeat" else "-"
            if k=="Repeat":
                errors.append(delta)
            if not l<=x-a<=r:
                print("Off center",j,w,l,x-a,r,choice)
        else:
            box=w=place="-"
            delta=r-l-i
        rows.append([k,j,i,file.stem if t else "-",a,y,w,place,choice,l,r,r-l,box,delta]+["-"]*5)
        if k!="First":
            print(*rows[-1][:14])
    assert len(new)==85 and len(errors)==10 and not set(prior)&set(new)
    return groups,prior,new,rows,np.array(errors)


def main():
    groups,prior,new,out,errors=measure()
    rng=np.random.default_rng(453)
    for group in ("Together","New","Earlier"):
        source={"Together":prior|new,"New":new,"Earlier":prior}[group]
        for choice in ("Clear","All"):
            data=[]
            for g in groups:
                take=[t for t in g if t in source and (choice=="All" or source[t][1]=="Clear")]
                if len({t[4] for t in take})!=2:
                    continue
                take.sort(key=lambda t:t[4])
                n=sum(t[4]=="Full" for t in take)
                widths=np.array([[source[t][0],t[-1]] for t in take])
                idx=np.tile(np.arange(len(take)),(5001,1))
                idx[1:]=rng.permuted(idx[1:],axis=1)
                values=np.log(widths[idx])
                typical=np.median(widths[:,0])
                random=rng.choice(errors,idx.shape)*rng.choice([-1,1],idx.shape)
                fake=np.log(np.maximum(1,typical+random))
                values=np.concatenate((values,fake[:,:,None]),axis=2)
                dif=values[:,:n]-values[:,n:].mean(axis=1)[:,None,:]
                for i in range(n):
                    data.append(dif[:,i])
            results=np.mean(data,axis=0)
            for kind,d in zip(("Eyes","Box","Equal"),results.T):
                ref=d[0] if kind!="Equal" else results[0,0]
                score=[len(data),100*np.expm1(ref),5000,sum(d[1:]<=ref+1e-9),
                       sum(abs(d[1:])>=abs(ref)-1e-9)]
                row=[kind]+["-"]*6+[group,choice]+["-"]*5+score
                print(*row)
                out.append(row)
    with (grid.ROOT/"meaning/room-all-eyes.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("kind card item file origin y word place choice left right width box error n percent tries below either".split())
        for row in out:
            w.writerow([round(float(x),6) if isinstance(x,float) else x for x in row])
    print(len(out))


if __name__=="__main__":
    main()
