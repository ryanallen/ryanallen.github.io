"""Measure the ordinary word breaks just before two doubtful words.

    python tools/room-gap-before.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np
import random

twins=importlib.import_module("room-gap-twins")


def eligible():
    pairs=list(twins.eligible())
    for p,end,why,versions,b,boxes in twins.src.sample():
        if "," not in b[0] or not any("," in v[0] for v in boxes[:-1]):
            continue
        pair=pairs.pop(0)
        if not pair or pair[1]==boxes[0]:
            yield None
            continue
        f,inner,last=pair
        assert last==b
        def before(word):
            prev=boxes[boxes.index(word)-1]
            return prev[0]+"+"+word[0],prev[4],word[2],word[3],word[5]
        yield f,before(inner),before(last)
    assert not pairs


def deck():
    pairs=list(eligible())
    assert len(pairs)==69
    data=[(f,v,side,i)
          for i,pair in enumerate(pairs) if pair for f,a,b in [pair]
          for side,v in enumerate((a,b))]
    assert len(data)==80
    rng=random.Random(467)
    idx=list(range(len(data)))
    cards=[(i,"First") for i in idx]+[(i,"Repeat") for i in rng.sample(idx,10)]
    cards.extend((i,"Drawn") for i in [4,12,18,21,27,36])
    rng.shuffle(cards)
    for i,k in cards:
        x=220+rng.randint(-16,16)
        if k=="Drawn":
            yield i,k,x-i//2,0,None
        else:
            f,v,side,m=data[i]
            a,c,b,d=map(int,v[1:5])
            yield i,k,round((a+c)/2)-x,round((b+d)/2),data[i]


def pictures():
    return [[t[0].resolve().as_uri() if t else "",a,y,0 if t else i,str(j)+" "+(t[1][0] if t else "")]
            for j,(i,k,a,y,t) in enumerate(deck(),1)]

READINGS="194-246 205-217 232-257 205-235 222-241 206-233 199-233 199-234 184-205 221-251 223-247 212-244 226-246 180-216 99-141? 263-274? 204-229? 202-243 204-247 196-224 219-248 191-256 207-225 200-235 190-211 188-219 201-245 200-248 237-264 212-239 203-254 216-237 180-221 214-255 196-219 187-229 187-227 200-236 190-242? 209-243 220-249 215-241 190-225 205-229 180-232 208-229 179-231 186-221 201-244 194-226 177-222 137-171? 180-223 217-246 185-224 230-280? 204-230 213-231 214-240 215-244 207-260 204-246 195-231 206-236 215-219 200-218 198-219 196-222 208-256 204-253 217-253 188-210? 236-278? 197-236 226-262 198-229 205-235 219-245 222-240 184-245 212-247 198-246 194-230 211-249 201-241 198-214? 215-251 246-279 201-226 223-262 186-214 214-241 190-221 211-251 214-255 213-235".split()

def observations():
    items=list(deck())
    assert len(items)==len(READINGS)==96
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
            file,v,side,m=t
            ref,word,place,split=file.stem,v[0],("Earlier","Last")[side],"Ordinary"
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
    assert len(pairs)==40
    for j,i,k,x,y,t,l,r,u in twins.observations():
        if k=="First":
            f,v,side,m,both=t
            if m in pairs:
                pairs[m][side+2]=(r-l,u,"Doubtful")
    rng=np.random.default_rng(467)
    for rule in ("Clear","All"):
        a,b,c,d=np.array([[p[j][0] for j in range(4)] for p in pairs.values()
                          if rule=="All" or not any(v[1] for v in p.values())]).T
        for group,left,right in [("Ordinary",a,b),("Doubtful",c,d),("Earlier",c,a),
                                 ("Last",d,b),("Extra",d-c,b-a),("Average",(c+d)/2,(a+b)/2)]:
            delta=right-left
            tests=rng.choice([-1,1],(5000,len(a)))@delta
            row=["Pairs"]+["-"]*8+[group,rule]+["-"]*4+[len(a),left.mean(),right.mean(),delta.mean(),
                 len(tests),sum(tests<=delta.sum()),sum(abs(tests)>=abs(delta.sum()))]
            print(*row)
            out.append(row)
    return out


def main():
    rows=evaluate()
    with (grid.ROOT/"meaning/room-gap-before.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("kind card item pair file origin y word place split choice left right width change n first second diff tries below either".split())
        for row in rows:
            w.writerow([round(float(x),6) if isinstance(x,float) else x for x in row])
    print(len(rows))


if __name__=="__main__":
    main()
