"""How does leaving out hard to measure words change the result?

    python tools/room-loss.py sources/corpora
"""
from collections import defaultdict
import csv
import grid
import importlib
import numpy as np
from PIL import Image

strips=importlib.import_module("room-strips")
N=2000


def sample():
    valid=strips.dots.pages()
    pos=strips.dots.boxes.boxes(valid)
    lines={r["locus"]:grid.words_of(r["body"],False) for r in grid.read_voynich()
           if r["page"] in valid and r["unit"]=="P" and not r["sequence"]}
    for p,(s,old,file,width,height) in valid.items():
        pool=defaultdict(list)
        for (l,j),(w,a,b,y) in pos[p].items():
            if l in lines and 1<j<len(lines[l]) and lines[l][j-1]==w:
                pool[w].append((a,b,y,l,j))
        mid=np.mean(np.percentile([i[2] for g in pool.values() for i in g],[10,90]))
        kept=defaultdict(list)
        with Image.open(file) as im:
            assert im.size==(width,height)
            arr=np.asarray(im.convert("L"))
            for w,v in sorted(pool.items()):
                if len({r[2]>=mid for r in v})<2:
                    continue
                for a,b,y,l,j in v:
                    base=strips.measure(arr,a,b,y,43,5)
                    if base:
                        passed=all(strips.measure(arr,a,b,y,*args) for args in strips.settings[1:])
                        kept[w].append((l,j,y>=mid,b-a,base[0],passed))
        yield p,s,old,kept


def spell(g,rng):
    left,right=([r for r in g if r[2]==side] for side in (False,True))
    if not left or not right:
        return
    d=np.array([r[3:5] for r in right])[:,None,:]-np.array([r[3:5] for r in left])[None,:,:]
    usable=np.array([[r[0]!=l[0] for l in left] for r in right])
    if not usable.any():
        return
    wins=(d>0)+.5*(d==0)
    baseline=wins[usable].mean(axis=0)
    def choose(rows):
        values=np.tile([r[5] for r in rows],(N+1,1))
        values[1:]=rng.permuted(values[1:],axis=1)
        return values
    use=choose(right)[:,:,None]&choose(left)[:,None,:]&usable
    if not use[0].any():
        return baseline,None
    n=use.sum(axis=(1,2))
    assert n.min()>0
    return baseline,(use[:,:,:,None]*wins).sum(axis=(1,2))/n[:,None]


def summarize(group,step,block):
    values=np.mean([r[0] for r in block],axis=0)
    rand=np.mean([r[1] for r in block],axis=0)
    for j,name in enumerate(("Box","Ink")):
        v=rand[:,j]
        row=[group,step,name,sum(r[2] for r in block),sum(r[3] for r in block),sum(r[4] for r in block),
             values[j],*np.quantile(v,[.025,.5,.975]),N,sum(v<=values[j]+1e-9),sum(v>=values[j]-1e-9)]
        yield [round(float(x),6) if isinstance(x,float) else x for x in row]


def reduce_level(d,rng,level):
    reduced={}
    for k,entries in d.items():
        all_values=[b[0] for b in entries]
        passing=[b for b in entries if b[1] is not None]
        means=np.mean(all_values,axis=0)
        if not passing:
            reduced[k]=(means,None)
            continue
        baseline=np.array(all_values)
        ids=rng.permuted(np.tile(np.arange(len(entries)),(N,1)),axis=1)[:,:len(passing)]
        rand=baseline[ids].mean(axis=1)
        actual=np.mean([v[0] for v in passing],axis=0)
        sub=[(actual,rand,len(passing)*int(level==2),len(passing)*int(level==1),int(level==0)*len(passing))]
        if level==0:
            sub.append((np.mean([v[1][0] for v in passing],axis=0),
                        np.mean([v[1][1:] for v in passing],axis=0),0,0,len(passing)))
        else:
            for children in zip(*(v[1] for v in passing)):
                a,b,c,e,f=zip(*children)
                sub.append((np.mean(a,axis=0),np.mean(b,axis=0),sum(c),sum(e),sum(f)))
        reduced[k]=(means,sub)
    return reduced


def examples():
    pages=strips.dots.pages()
    boxes=strips.dots.boxes.boxes(pages)
    for line,j in [["f78r.3",3],["f78r.34",3],["f75r.10",7],["f75r.37",2],["f75r.11",5],["f39r.7",7],["f39r.16",4],["f75r.14",7],["f75r.40",3]]:
        p=line.split(".")[0]
        with Image.open(pages[p][2]) as im:
            arr=np.asarray(im.convert("L"))
        w,a,b,y=boxes[p][line,j]
        print(line,j,w,[round(float(m[0]),1) if (m:=strips.measure(arr,a,b,y+dy,43,5)) else "-"
                        for dy in (-14,-7,0,7,14)])


def main():
    examples()
    rng=np.random.default_rng(427)
    data=defaultdict(lambda:defaultdict(list))
    for p,s,old,groups in sample():
        for g in groups.values():
            t=spell(g,rng)
            if t is not None:
                data["First" if old else "Others"][s,p].append(t)
    rows=[]
    for name,pages in data.items():
        bypage=reduce_level(pages,rng,0)
        sheets=defaultdict(list)
        for (s,p),v in bypage.items():
            sheets[s].append(v)
        bysheet=reduce_level(sheets,rng,1)
        baseline,stages=reduce_level({"all":list(bysheet.values())},rng,2)["all"]
        assert stages[0][2]==11 and stages[1][3]==(31 if name=="First" else 16)
        print(name,baseline)
        sizes=[len(sheets),len(pages),sum(map(len,pages.values()))]
        for j,(step,b) in enumerate(zip(("Sheets","Pages","Spellings","Copies"),stages)):
            sizes[min(j,2)]=b[2+min(j,2)]
            for row in summarize(name,step,[(b[0],b[1],*sizes)]):
                row[3:6]=[sizes[i] if i<=j else "-" for i in range(3)]
                rows.append(row[:6]+[round(float(baseline[int(row[2]=="Ink")]),6)]+row[6:])
                print(*rows[-1])
    with (grid.ROOT/"meaning/room-loss.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("group level measure sheets pages types base score low mid high tries below above".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
