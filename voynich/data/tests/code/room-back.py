"""Compare the last space with the space before it in the same line of ink.

    python tools/room-back.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import itertools
import random
import numpy as np

last=importlib.import_module("room-lastink")


def sample():
    seen,checks=last.measures()
    ends,_=last.eleven.measure()
    first={r[1]:r[4] for r in checks if r[2]=="First"}
    data=[]
    for p,lines in sorted(seen.items()):
        for l,(w,g,u) in lines.items():
            if g is not None:
                data.append((p,l,first[l],ends[p][l][0]-w-g,380))
    assert len(data)==131
    rng=random.Random(370)
    data.extend([(p,l,i,x,k) for (p,l,i,x,_),k in zip(rng.sample(data,9),[344,402,350,367,393,410,341,355,397])])
    data.extend([("Drawn",str(i),0,gap,w) for i,(gap,w) in enumerate([(33,163),(0,127),(22,201),(-10,84)])])
    rng.shuffle(data)
    return data


def pictures():
    views=last.eleven.pictures()
    cards=sample()
    pages={p for p,*_ in cards if p!="Drawn"}
    assert pages<={r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    guide={r["locus"]:" ".join(grid.words_of(r["body"],False)[-3:])
           for p in pages for raw in (grid.TEXT/(p+".txt")).read_text(encoding="utf8").splitlines()
           if "<->" not in raw for r in grid.read_page(p,raw,{}) if r["unit"]=="P" and not r["sequence"]}
    result=[]
    for p,l,i,x,k in cards:
        if p=="Drawn":
            result.append(["",0,x,k,"test",380])
        else:
            src,w,_,y,label=views[i-1]
            assert src.endswith("-"+p+".jpg") and guide[l].endswith(label)
            result.append([src,w,x-k,y,guide[l],k])
    return result


def measured():
    marks="257-276 238-271 256-270 51-73 118-136 180-200 188-228 191-228 150-187 206-251 157-204 287-307 209-228 185-204 214-228 203-244 160-200 240-246 13-32 135-175 160-177 221-246 268-287 181-219 293-323 161-190 240-259 197-236 108-133 189-208 218-235 164-193 241-267 207-219 189-202 198-213 280-296 70-100 230-248 300-320 275-288 219-242 157-179 155-189 x-x 34-39 152-174 189-219 211-232 192-214 238-270 298-332 217-245 233-263 191-212 310-328 217-232 198-230 156-196 202-232 116-159 253-272 207-240 205-227 262-293 288-327 263-288 146-174 162-216 191-219 174-193 237-271 220-246 164-212 127-141 178-220 259-299 121-141 184-214 209-232 174-212 190-214 196-220 179-212 182-230 272-296 90-112 199-234 246-278 237-263 201-234 167-200 224-238 111-152 241-264 227-242 256-291 233-258 269-285 253-253 286-305 228-247 153-186 194-207 73-109 264-301 214-237 158-198 231-261 139-158 175-208 200-235 292-314 142-181 243-257 173-196 142-165 208-236 229-260 226-251 198-217 178-211 201-224 178-215 215-245 207-230 192-203 253-277 187-201 101-150 186-227 271-300 109-146 151-190 186-209 268-294 215-251 192-216 164-187 306-296 232-269 184-217 224-250 240-255".split()
    order=sample()
    assert len(marks)==len(order)==144
    previous=defaultdict(dict)
    checks=[]
    for j,((p,l,card,x,k),pair) in enumerate(zip(order,marks),1):
        if pair=="x-x":
            assert j==45
            checks.append([p,l,"Unclear",j,card,"-","-",k,"-","-","-","-"])
            continue
        a,b=(-230,-174) if j==46 else map(int,pair.split("-"))
        end=380 if p=="Drawn" else k
        width=end-b
        space=b-a
        ds=dw="-"
        if p=="Drawn":
            kind="Drawing"
            dw,ds=width-k,space-x
        elif l in previous[p]:
            kind="Repeat"
            w,g=previous[p][l]
            dw,ds=width-w,space-g
        else:
            kind="First"
            previous[p][l]=(width,space)
        checks.append([p,l,kind,j,card,a,b,end,width,space,dw,ds])
    return previous,checks


def scores(pages,sheets,rng):
    keys=sorted(pages)
    x=np.array([np.mean(pages[p],axis=0) for p in keys])
    prior,end,g,h=x.mean(axis=0)
    gap=x[:,3]-x[:,2]
    width=x[:,1]-x[:,0]
    ids=sorted({sheets[p] for p in keys})
    flips=np.array(list(itertools.product([-1,1],repeat=len(ids))))[:,[ids.index(sheets[p]) for p in keys]]
    def extreme(vals):
        return int((np.abs(flips@vals)>=abs(vals.sum())-1e-9).sum())
    fake=[]
    for p in keys:
        a=np.array(pages[p])
        fake.append((rng.choice([1,-1],(10000,len(a)))@(a[:,3]-a[:,2]))/len(a))
    return [len(keys),sum(map(len,pages.values())),prior,end,g,h,h-g,int(sum(gap<0)),len(flips),extreme(gap),
            extreme(width),int((np.abs(np.mean(fake,axis=0))>=abs(h-g)-1e-9).sum())]


def main():
    prev,checks=measured()
    for r in checks:
        if r[2]!="First":
            print(r)
    seen,_=last.measures()
    coords=last.eleven.ink.b.boxes(seen)
    sheet={r["page"]:r["sheet"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    rng=np.random.default_rng(370)
    groups=defaultdict(lambda:defaultdict(list))
    for p,v in prev.items():
        for l,(width,gap) in v.items():
            w,g,u=seen[p][l]
            item=np.array([width,w,gap,g])/u
            groups["Ink"][p].append(item)
            if min(gap,g)>=0:
                groups["No overlap"][p].append(item)
            if l!="f107r.24":
                groups["Omit long"][p].append(item)
            row={j:s for (k,j),s in coords[p].items() if k==l}
            n=max(row)
            if n-1 in row and n-2 in row:
                a,b,c=[row[n-j] for j in (2,1,0)]
                groups["Same lines"][p].append(item)
                groups["Boxes"][p].append(np.array([b[2]-b[1],c[2]-c[1],b[1]-a[2],c[1]-b[2]])/u)
    rows=[]
    for name,pages in groups.items():
        vals=scores(pages,sheet,rng)
        print(name,*[round(float(x),5) if isinstance(x,float) else x for x in vals])
        rows.append(["Together","-",name]+["-"]*9+vals)
        for p,v in sorted(pages.items()):
            rows.append([p,"-",name]+["-"]*9+[1,len(v),*np.mean(v,axis=0)]+["-"]*6)
    rows.extend([r+["-"]*12 for r in checks])
    with (grid.ROOT/"meaning/room-back.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page line kind card first prior start end width gap dw ds pages n before last earlier space change less swaps gs ws fake".split())
        for row in rows:
            assert len(row)==24
            w.writerow([round(float(x),5) if isinstance(x,float) else x for x in row])
    print(len(rows))


if __name__=="__main__":
    main()
