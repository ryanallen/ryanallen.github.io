"""Read two doubtful gaps on the same line from the scans.

    python tools/room-gap-twins.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np
import random

src=importlib.import_module("room-edge-back")


def eligible():
    valid=src.src.dots.pages()
    for p,end,why,versions,b,boxes in src.sample():
        w=b[0]
        if "," not in w or not any("," in v[0] for v in boxes[:-1]):
            continue
        inside=[v for v in boxes[:-1] if v[0].count(",")==1 and v[0].replace(",","").isalpha()]
        if w.count(",")!=1 or not w.replace(",","").isalpha() or not inside:
            yield None
            continue
        yield valid[p][2],inside[-1],b


def deck():
    pairs=list(eligible())
    assert len(pairs)==69
    data=[(f,v,side,i,all(t[0].replace(",","+")==t[1] for t in (a,b)))
          for i,pair in enumerate(pairs) if pair for f,a,b in [pair]
          for side,v in enumerate((a,b))]
    assert len(data)==96
    rng=random.Random(466)
    idx=list(range(len(data)))
    cards=[(i,"First") for i in idx]+[(i,"Repeat") for i in rng.sample(idx,10)]
    cards.extend((i,"Drawn") for i in [2,6,9,13,19,28])
    rng.shuffle(cards)
    for i,k in cards:
        x=220+rng.randint(-16,16)
        if k=="Drawn":
            yield i,k,x-i//2,0,None
        else:
            f,v,side,m,both=data[i]
            a,b,c,d=map(int,v[2:6])
            yield i,k,round((a+c)/2)-x,round((b+d)/2),data[i]


def pictures():
    return [[t[0].resolve().as_uri() if t else "",a,y,0 if t else i,str(j)+" "+(t[1][0] if t else "")]
            for j,(i,k,a,y,t) in enumerate(deck(),1)]

READINGS="300-323 133-145 160-183 239-255 151-168 231-244 310-327? 275-291 237-254? 275-287 202-221 169-194 183-205 194-215? 222-240 296-307 216-244 188-212 155-182 239-261? 193-217 231-249 234-236 205-227? 311-328 158-174 164-178 169-191 94-110 206-235 242-263? 198-211 200-227 206-231 225-240 214-229 169-192 191-207 324-347 188-205 250-268 204-227? 234-249? 218-235? 265-279? 196-216 189-202? 255-278 214-233 155-170 228-249 235-253 186-209 211-231 147-165 220-244 251-273 220-247 216-239 230-258 199-211 218-244 189-206 244-265 219-235 150-174 252-277 219-231 226-248? 256-277 206-222 159-178 313-327 276-290 271-295 130-145 263-274 191-216 165-177 253-274 155-167 233-239 115-120? 149-171 157-173 182-213 241-259 231-244 205-222 236-252 161-174 211-223 174-193 259-277 322-338 224-237 206-222 249-265 224-242 235-249 277-292 216-232 226-235 199-214 263-281 226-241 207-225 210-225 155-176? 182-196 216-234 222-239".split()


def observations():
    items=list(deck())
    assert len(items)==len(READINGS)==112
    for j,((i,k,x,y,t),s) in enumerate(zip(items,READINGS),1):
        l,r=map(int,s.rstrip("?").split("-"))
        yield j,i,k,x,y,t,l,r,s.endswith("?")


def evaluate():
    first={i:r-l for j,i,k,x,y,t,l,r,u in observations() if k=="First"}
    pairs={}
    out=[]
    for j,i,k,x,y,t,l,r,u in observations():
        change="-"
        if t:
            file,v,side,m,both=t
            ref,word,place,split=file.stem,v[0],("Earlier","Last")[side],("Other","Both")[both]
            if k=="First":
                pairs.setdefault(m,{})[side]=(r-l,u,split)
            else:
                change=r-l-first[i]
        else:
            ref=word=place=split=m="-"
            change=r-l-i
        row=[k,j,i,m,ref,x,y,word,place,split,"Unsure" if u else "Clear",l,r,r-l,change]+["-"]*7
        out.append(row)
        if k!="First":
            print(*row[:15])
    assert len(pairs)==48
    rng=np.random.default_rng(466)
    for rule in ("Clear","All"):
        for group in ("Together","Both","Other"):
            a,b=np.array([[p[0][0],p[1][0]] for p in pairs.values()
                          if (rule=="All" or not (p[0][1] or p[1][1]))
                          and group in ("Together",p[0][2])]).T
            d=b-a
            tests=rng.choice([-1,1],(5000,len(a)))@d
            row=["Pairs"]+["-"]*8+[group,rule]+["-"]*4+[len(a),a.mean(),b.mean(),d.mean(),
                 len(tests),sum(tests<=d.sum()),sum(abs(tests)>=abs(d.sum()))]
            print(*row)
            out.append(row)
    return out


def main():
    rows=evaluate()
    with (grid.ROOT/"meaning/room-gap-twins.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("kind card item pair file origin y word place split choice left right width change n earlier last diff tries below either".split())
        for row in rows:
            w.writerow([round(float(x),6) if isinstance(x,float) else x for x in row])
    print(len(rows))


if __name__=="__main__":
    main()
