"""Move whole paragraphs among sides while comparing whole leaves.

    python tools/star-chunks.py sources/corpora
"""
import csv
import grid
import importlib
import itertools
import numpy as np

src=importlib.import_module("star-leaves")
N=5000
features=["dy","ed","al"]


def groups():
    nums,words=src.leaves()
    lines=grid.read_voynich()
    for num,ws in zip(nums,zip(words[::2],words[1::2])):
        for side,orig in zip("rv",ws):
            name=f"f{num}{side}"
            paras=[]
            for r in lines:
                if r["page"]==name and r["unit"]=="P" and not r["sequence"]:
                    if r["start"]:
                        paras.append([])
                    paras[-1].append([w for w in grid.words_of(r["body"],False) if w.isalpha()])
            assert [w for para in paras for line in para for w in line]==orig
            yield name,paras


def indicators(w):
    return [1,w.endswith("dy"),"ed" in w,"al" in w]


def prepare(data,kind):
    sizes=[]
    groups=[]
    for name,paras in data:
        lines=[line for p in paras for line in p]
        if kind=="Words":
            values=[indicators(w) for line in lines for w in line]
        elif kind=="Lines":
            values=[np.sum([indicators(w) for w in line],axis=0) for line in lines if line]
        else:
            values=[np.sum([indicators(w) for line in p for w in line],axis=0) for p in paras]
        sizes.append(len(values))
        groups.extend(values)
    print(kind,len(groups),sizes)
    return np.array(groups),np.cumsum([0]+sizes[:-1])


def contrast(array,starts):
    counts=np.add.reduceat(array,starts,axis=1)
    rates=counts[:,:,1:]/counts[:,:,:1]
    leaves=(rates[:,::2]+rates[:,1::2])/2
    return (leaves*7-leaves.sum(axis=1,keepdims=True))/6

def rows():
    data=list(groups())
    for name,paras in data:
        words=np.array([indicators(w) for p in paras for line in p for w in line])
        for f,bits in zip(features,words[:,1:].T):
            runs=[(b,len(list(g))) for b,g in itertools.groupby(bits)]
            best=[max((v for b,v in runs if b==mark),default=0) for mark in (1,0)]
            yield [name,f,len(bits),sum(bits),*best]+["-"]*4
    rng=np.random.default_rng(472)
    for kind in ("Words","Lines","Paragraphs"):
        units,starts=prepare(data,kind)
        goal=contrast(units[None,:,:],starts)[0,0]
        direction=np.array([-1,-1,1])
        assert (goal*direction>0).all()
        trials=[]
        for _ in range(N//50):
            order=rng.permuted(np.tile(np.arange(len(units)),(50,1)),axis=1)
            trials.append(contrast(units[order],starts))
        trials=np.concatenate(trials)
        hits=abs(trials)>=abs(goal)-1e-10
        together=(trials*direction>=goal*direction-1e-10).all(axis=2)
        for j,f in enumerate(features):
            yield [kind,f,len(units),"-","-","-",goal[j],N,hits[:,0,j].sum(),
                   hits[:,:,j].any(axis=1).sum()]
        yield [kind,"All",len(units),"-","-","-","-",N,together[:,0].sum(),together.any(axis=1).sum()]


def main():
    with (grid.ROOT/"meaning/star-chunks.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("test pair size hits run gap diff tries first any".split())
        vals=list(rows())
        for row in vals:
            w.writerow([round(float(v),6) if isinstance(v,float) else v for v in row])
            if row[7]!="-" or row[0].startswith("f58"):
                print(*row)
        print(len(vals),max(row[4] for row in vals if row[7]=="-"))


if __name__=="__main__":
    main()
