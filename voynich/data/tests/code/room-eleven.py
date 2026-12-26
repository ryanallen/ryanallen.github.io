"""Measure the twelve ends of each check page against a ruler.

    python tools/room-eleven.py sources/corpora

Ruler cards show 480 by 120 pixels. Tick 240 is the center.
"""
import csv
from collections import defaultdict
import grid
import importlib
import random
import numpy as np

pile=importlib.import_module("room-pile")
ink=pile.share.sizes.ink


def sample():
    pages={r["page"] for r in grid.read_tsv(grid.ROOT/"meaning/room-pile.tsv")
           if r["group"]=="Check" and r["page"]!="Together"}
    assert len(pages)==11 and pages<={r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    coords=ink.b.boxes(pages)
    cards=[]
    for p in sorted(pages):
        ends,unit=ink.rows(p,coords[p])
        mid=round(np.median([x for _,x,y in ends]))
        guide={r["locus"]:" ".join(grid.words_of(r["body"],False)[-2:])
               for raw in (grid.TEXT/(p+".txt")).read_text(encoding="utf8").splitlines()
               if "<->" not in raw for r in grid.read_page(p,raw,{}) if r["unit"]=="P" and not r["sequence"]}
        for loc,x,y in ends:
            cards.append((p,loc,mid,round(y),guide[loc],x,unit))
    assert len(cards)==132
    rng=random.Random(365)
    cards+=rng.sample(cards,8)+[("Drawn",str(k),0,w,"test",w//2,1) for k,w in enumerate([104,142,76,182])]
    rng.shuffle(cards)
    return [(p,l,x+rng.randint(-25,25),y,g,b,u) for p,l,x,y,g,b,u in cards]


def pictures():
    gb=importlib.import_module("gap-blind")
    data=[]
    for p,loc,x,y,g,b,u in sample():
        if p=="Drawn":
            data.append(["",0,240-x,y,g])
            continue
        assert p in gb.allowed
        path=gb.files[p]
        item=gb.manifest[int(path.name[:3])-1]
        assert item["label"]["none"]==[p[1:]] and path.name[4:]==p+".jpg"
        data.append([path.as_uri(),item["width"],x,y,g])
    return data


def measure():
    guesses="222 226 255 210 293 258 305 275 235 288 220 196 310 230 238 166 248 182 236 292 188 180 284 290 231 125 220 219 239 242 276 245 257 207 210 175 227 302 336 241 297 208 214 257 272 247 234 237 276 x 362 187 301 275 x 340 203 262 272 302 231 300 252 268 232 240 220 247 146 186 297 264 216 202 277 337 306 305 157 337 295 293 259 235 282 357 232 195 278 261 236 188 298 265 242 264 x 216 275 227 x 242 272 313 244 256 278 266 214 304 280 247 295 344 268 199 232 261 200 271 219 269 235 255 293 237 335 273 212 243 217 263 235 283 211 262 191 184 188 250 332 185 279 305".split()
    wider={50:310,55:308,97:240,101:154}
    cards=sample()
    assert len(guesses)==len(cards)==144
    ends=defaultdict(dict)
    checks=[]
    for i,((p,l,x,y,guide,box,unit),g) in enumerate(zip(cards,guesses),1):
        call=wider[i] if g=="x" else int(g)
        pos=x-240+call
        kind="First"
        if p=="Drawn":
            kind="Drawing"
            diff=abs(pos-box)
        elif l in ends[p]:
            kind="Repeat"
            diff=abs(pos-ends[p][l][0])
        else:
            ends[p][l]=(pos,box,unit)
            diff="-"
        checks.append([p,kind,i,l,guide,x-240,g,call,pos,box,diff]+["-"]*6)
    return ends,checks


def main():
    ends,checks=measure()
    rows=[]
    for kind in ("Drawing","Repeat"):
        print(kind,[r[10] for r in checks if r[1]==kind])
    frames=defaultdict(list)
    for p,lines in sorted(ends.items()):
        assert len(lines)==12
        a,b,u=np.array(list(lines.values())).T
        for kind,v in [("Boxes",b),("Ruler",a)]:
            s=np.std(v/u,ddof=1)
            c=pile.most(v[:,None]/u[:,None],1/3)[0]
            frames[kind].append((s,c))
            rows.append([p,kind]+["-"]*9+[round(s,5),c]+["-"]*4)
        print(p,frames["Boxes"][-1],frames["Ruler"][-1])
    models=defaultdict(list)
    for p,part,rule,error,d in pile.models():
        if part=="Check" and rule!="Boxes":
            assert p in ends
            models[rule,error].append((d.std(axis=0,ddof=1),pile.most(d,1/3)))
    summary=[]
    for kind,pages in frames.items():
        s,c=np.median(pages,axis=0)
        print(kind,round(s,5),c)
        for (rule,error),books in models.items():
            assert len(books)==len(pages)==11
            a,b=np.median(books,axis=0)
            both=int(np.sum((a<=s)&(b<=c)))
            summary.append(["Together",kind]+["-"]*9+[round(s,5),c,rule,round(error,5),
                            int(np.sum(a<=s)),both])
            print(rule,round(error,3),both)
    rows=summary+rows+checks
    with (grid.ROOT/"meaning/room-eleven.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page kind card line guide left first call end box miss spread strip rule error tight both".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
