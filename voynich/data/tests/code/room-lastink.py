"""Read the start of each last word and the end of the word before it.

    python tools/room-lastink.py sources/corpora

Use the right edges from room-eleven. The ruler cards span 480 by 160
pixels. Show a red tick below the earlier estimate of the last edge.
"""
import csv
from collections import defaultdict
import grid
import importlib
import random
import numpy as np

recheck=importlib.import_module("room-recheck")
eleven=recheck.eleven


def sample():
    ends,checks=eleven.measure()
    data=[(p,l,i,ends[p][l][0],380) for p,kind,i,l,*_ in checks if kind=="First"]
    rng=random.Random(368)
    data.extend([(p,l,i,x,k) for (p,l,i,x,_),k in zip(rng.sample(data,8),[346,400,351,365,403,409,337,356])])
    data.extend([("Drawn",str(i),0,gap,w) for i,(gap,w) in enumerate([(30,156),(0,115),(17,180),(-12,92)])])
    rng.shuffle(data)
    return data


def pictures():
    views=eleven.pictures()
    result=[]
    for p,l,i,x,k in sample():
        if p=="Drawn":
            result.append(["",0,x,k,"test",380])
        else:
            src,w,_,y,label=views[i-1]
            assert src.endswith("-"+p+".jpg")
            result.append([src,w,x-k,y,label,k])
    return result


def measures():
    guesses="182-210 204-238 103-135 156-183 194-209 304-328 143-173 242-270 274-294 200-221 223-240 266-277 307-327 267-284 289-306 265-284 219-249 194-224 306-328 209-237 273-301 232-261 300-306 266-293 224-246 307-327 184-200 199-223 266-306 287-306 226-247 270-291 221-245 197-223 314-335 169-185 243-270 257-272 295-313 156-174 214-246 165-189 186-215 246-265 207-248 190-233 238-261 310-325 156-166 205-232 138-158 230-249 258-269 198-228 163-200 216-239 205-238 175-211 169-202 242-255 213-240 158-184 265-285 255-270 168-191 299-311 289-305 253-274 287-304 205-237 197-220 300-288 220-272 228-246 162-182 202-224 236-269 194-223 227-261 261-274 216-234 235-260 217-237 217-248 265-265 220-239 205-219 x-264 224-248 185-206 241-264 236-261 172-205 143-185 124-156 193-209 244-258 158-187 236-264 165-169 292-306 146-179 177-221 265-282 275-303 183-200 234-261 244-265 198-227 262-296 232-254 303-321 272-298 168-182 129-169 304-324 255-285 161-186 256-258 146-186 287-302 160-198 237-252 192-213 212-240 207-232 287-317 123-151 264-286 269-275 162-182 243-269 123-153 235-275 239-250 219-254 109-136 238-260 226-223 260-289 280-298 203-233 196-238 218-241".split()
    order=sample()
    assert len(order)==len(guesses)==144
    ends,_=eleven.measure()
    seen=defaultdict(dict)
    checks=[]
    for j,((p,l,i,x,k),guess) in enumerate(zip(order,guesses),1):
        a,b=guess.split("-")
        b=int(b)
        space=b-int(a) if a!="x" else None
        last=k if p!="Drawn" else 380
        w=last-b
        assert w>0
        dw=ds="-"
        if p=="Drawn":
            kind="Drawing"
            dw=w-k
            ds=space-x
        elif l in seen[p]:
            kind="Repeat"
            width,gap,_=seen[p][l]
            dw=w-width
            ds=space-gap if None not in (space,gap) else "-"
        else:
            kind="First"
            seen[p][l]=(w,space,ends[p][l][2])
        checks.append([p,l,kind,j,i,a,b,last,w,space if space is not None else "-",dw,ds])
    assert len(seen)==11 and all(len(v)==12 for v in seen.values())
    return seen,checks


def averages(rows,zero):
    widths=[w/u for w,g,u in rows]
    gaps=[max(0,g)/u for w,g,u in rows if g is not None and (zero or g>=0)]
    return np.mean(gaps),np.mean(widths)


def main():
    seen,checks=measures()
    for r in checks:
        if r[2]!="First":
            print(r)
    rows=[r+["-"]*9 for r in checks]
    print("Unknown and negative",sum(g is None for v in seen.values() for _,g,_ in v.values()),
          sum(g is not None and g<0 for v in seen.values() for _,g,_ in v.values()))
    targets={"Box widths":recheck.target()}
    for zero in (False,True):
        name="Zero" if zero else "Ink"
        scores=[]
        for p,v in sorted(seen.items()):
            a,b=averages(v.values(),zero)
            scores.append((a,b))
            rows.append([p,"-",name]+["-"]*9+[round(a,5),round(b,5)]+["-"]*7)
        targets[name]=np.array([*targets["Box widths"][:2],*np.mean(scores,axis=0)])
        print(name,targets[name])
    summary=[]
    for r,made in recheck.trials():
        for name,t in targets.items():
            counts=recheck.counts(made,t)
            row=["Together","-",name]+["-"]*9+[round(t[2],5),round(t[3],5),r["wobble"],r["squeeze"],
                 r["limit"],round(np.median(made[2]),5),round(np.median(made[3]),5),*counts[-2:]]
            summary.append(row)
            print(name,*row[12:])
    assert all(len(r)==21 for r in rows+summary)
    with (grid.ROOT/"meaning/room-lastink.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page line kind card earlier prior start end width gap dw ds space word wobble squeeze pct fake made three four".split())
        w.writerows(summary+rows)
    print(len(rows)+len(summary))


if __name__=="__main__":
    main()
