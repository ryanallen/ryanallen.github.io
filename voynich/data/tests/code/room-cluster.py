"""Find the last group of ink marks touching a line, independent of its last box.

    python tools/room-cluster.py sources/corpora
"""
import csv
import cv2
import grid
import importlib
import numpy as np
from statistics import median

slots=importlib.import_module("room-slots")
ink=slots.ink
marks=importlib.import_module("room-marks")
cv2.setNumThreads(1)


def end(mask,y,width):
    # Full components are measured in a strip taller than the body band.
    lo=max(0,round(y-2*width))
    hi=round(y+2*width)
    parts=[]
    n,labels,stats,_=cv2.connectedComponentsWithStats(mask[lo:hi],connectivity=8)
    for i in range(1,n):
        x,t,w,h,area=map(int,stats[i])
        if area<width*width/32 or not width/4<=h<=2.5*width or w>4*width:
            continue
        upper=max(0,round(y-.33*width)-lo)
        lower=round(y+.57*width)-lo
        if np.any(labels[upper:lower,x:x+w]==i):
            parts.append((x,x+w-1))
    groups=[]
    for left,right in sorted(parts):
        if groups and left-groups[-1][1]-1<=.75*width:
            a,b,c=groups[-1]
            groups[-1]=(a,max(b,right),c+1)
        else:
            groups.append((left,right,1))
    return max((b for a,b,c in groups if b-a+1>=width and c>=2),default=None)


def controls():
    for name in ("Plain","Dot","High number","Long curve","Close number"):
        mask=np.zeros((200,510),np.uint8)
        for x in range(60,301,20):
            mask[85:120,x:x+6]=1
        if name=="Dot":
            mask[102:105,315:318]=1
        if name in ("High number","Close number"):
            cv2.putText(mask,"21",(315,70 if name=="High number" else 118),cv2.FONT_HERSHEY_SIMPLEX,1,1,3)
        if name=="Long curve":
            cv2.ellipse(mask,(420,100),(45,76),0,0,360,1,4)
        value=end(mask,100,40)
        yield [name,"Test",40,305,"-",value if value is not None else "Missing","-","-","-","-","-"]


def scan(key,coord):
    assert key in slots.gb.allowed
    ends,width=ink.rows(key,coord)
    rail=round(median(e[1] for e in ends))
    gray=cv2.imread(str(slots.gb.files[key]),0)
    left=max(0,round(rail-9*width))
    strip=gray[:,left:round(rail+4*width)]
    bg=cv2.medianBlur(cv2.resize(strip,None,fx=.125,fy=.125,interpolation=cv2.INTER_AREA),31)
    bg=cv2.resize(bg,(strip.shape[1],strip.shape[0]))
    mask=((cv2.subtract(bg,cv2.GaussianBlur(strip,(0,0),1.2))>25)&(bg>110)).astype(np.uint8)
    def edge(y):
        z=end(mask,y,width)
        return left+z if z is not None else "Missing"
    def distance(z,x):
        return round(abs(z-x)/width,5) if z!="Missing" else "Missing"
    for i,(l,x,y) in enumerate(ends):
        found=edge(y)
        below=error="-"
        if i+1<len(ends) and 1.4*width<=ends[i+1][2]-y<=3.8*width:
            below=edge((ends[i+1][2]+y)/2)
            error=distance(below,x)
        wrong=round(median(abs(found-z) for loc,z,q in ends if loc!=l)/width,5) if found!="Missing" else "Missing"
        yield [key,l,round(width,3),x,marks.observations.get(l,"-"),found,distance(found,x),wrong,below,error,
               sum(abs(found-z)<=width for loc,z,q in ends if loc!=l) if found!="Missing" else 0]


def main():
    keys=ink.selected()&slots.gb.allowed
    coord=ink.b.boxes(keys)
    items=[r for key in sorted(keys) for r in scan(key,coord[key])]
    prior={r["line"]:r["darker"] for r in grid.read_tsv(grid.ROOT/"meaning/room-ink.tsv")}
    assert len(items)==372 and all(r[1] in prior for r in items)
    def match(x):
        return x not in ("Missing","-") and float(x)<=1
    for rows in [items,[r for r in items if r[4]=="-"],[r for r in items if r[4]!="-"]]:
        paired=[r for r in rows if r[9]!="-"]
        print(len(rows),sum(match(prior[r[1]]) for r in rows),sum(r[5]=="Missing" for r in rows),
              sum(match(r[6]) for r in rows),sum(match(r[7]) for r in rows),
              sum(r[10] for r in rows),len(rows)*11)
        print("Paired",len(paired),sum(match(r[6]) for r in paired),sum(match(r[9]) for r in paired),
              sum(r[9]=="Missing" for r in paired))
    print([(r[1],r[4],r[6]) for r in items if r[4] in ("Page number","Small spot","Curved outline beside the text","Green leaf","Gutter")])
    samples=list(controls())
    print([(r[0],r[5]) for r in samples])
    with (grid.ROOT/"meaning/room-cluster.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page line sign box mark found error other below lower count".split())
        w.writerows(items+samples)
    print(len(items+samples))


if __name__=="__main__":
    main()
