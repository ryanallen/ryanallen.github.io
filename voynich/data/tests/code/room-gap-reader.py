"""Where did Takahashi put the space?

    python tools/room-gap-reader.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np

twins=importlib.import_module("room-gap-twins")


def read(v,versions):
    target=v[0].replace(",","")
    for j in (0,1):
        text="".join(versions[j])
        ix=text.find(target)
        if ix<0 or text.find(target,ix+1)>=0:
            return "No match"
    pos=ix+v[0].index(",")
    if pos in np.cumsum(list(map(len,versions[1]))):
        return "Split"
    if pos in np.cumsum(list(map(len,versions[4]))):
        return "Unsure"
    return "Joined"


def observations():
    lines=[versions for p,end,why,versions,b,boxes in twins.src.sample()
           if "," in b[0] and any("," in v[0] for v in boxes[:-1])]
    assert len(lines)==69
    for j,i,k,x,y,t,l,r,u in twins.observations():
        if k=="First":
            file,v,side,m,both=t
            yield j,m,side,r-l,u,read(v,lines[m])

def compare(data):
    rng=np.random.default_rng(469)
    for rule in ("Clear","All"):
        keep={(m,s):(w,d) for j,m,s,w,u,d in data if (rule=="All" or not u)
              and d in ("Split","Joined")}
        for s,name in enumerate(("Earlier","Last","Paired")):
            if s==2:
                pairs=[]
                for m in range(69):
                    widths={keep[m,t][1]:keep[m,t][0] for t in (0,1) if (m,t) in keep}
                    if len(widths)==2:
                        pairs.append([widths["Split"],widths["Joined"]])
                a,b=np.asarray(pairs,dtype=int).reshape(-1,2).T
            else:
                a,b=[np.array([w for (m,t),(w,decision) in keep.items()
                               if t==s and decision==d]) for d in ("Split","Joined")]
            row=[rule,name,len(a),len(b)]
            if not len(a) or not len(b):
                yield row+["-"]*7
                continue
            if s==2:
                gaps=a-b
                tests=(rng.choice([-1,1],(5000,len(a)))@gaps)/len(a)
            else:
                gaps=a[:,None]-b
                mixed=rng.permuted(np.tile(np.r_[a,b],(5000,1)),axis=1)
                tests=mixed[:,:len(a)].mean(axis=1)-mixed[:,len(a):].mean(axis=1)
            diff=a.mean()-b.mean()
            score=((gaps>0)+.5*(gaps==0)).mean()
            yield row+[a.mean(),b.mean(),diff,score,len(tests),sum(tests>=diff-1e-9),
                       sum(abs(tests)>=abs(diff)-1e-9)]


def main():
    data=list(observations())
    assert len(data)==96
    for label in ("No match","Unsure","Joined","Split"):
        print(label,sum(r[-1]==label for r in data))
    with (grid.ROOT/"meaning/room-gap-reader.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("card pair width answer rule place splits joins split join diff wins tries high either".split())
        for j,m,s,width,u,decision in data:
            w.writerow([j,m,width,decision,"Unsure" if u else "Clear",("Earlier","Last")[s]]+["-"]*9)
        for row in compare(data):
            print(*row)
            w.writerow(["-"]*4+[round(float(v),6) if isinstance(v,float) else v for v in row])


if __name__=="__main__":
    main()
