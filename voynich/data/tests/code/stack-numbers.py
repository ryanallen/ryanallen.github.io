"""Which of the selected starts differ by numbered signs or position of spaces?

    python tools/stack-numbers.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np
from collections import defaultdict

copies=importlib.import_module("stack-copies")
labels=["Exact","Numbered","Spacing","Both","Other"]
N=2000


def classify(line,word):
    target=word+("q","o")
    found=[]
    flat=sum(line,())
    boundaries=set(np.cumsum([0]+list(map(len,line))))
    for i in range(len(flat)-5):
        segment=flat[i:i+6]
        if any(a!=b and not b.startswith("@") for a,b in zip(target,segment)):
            continue
        spaced=(i in boundaries and i+4 in boundaries and not any(i+k in boundaries for k in (1,2,3,5)))
        idx=int(segment!=target)+2*int(not spaced)
        value="".join((" " if j and i+j in boundaries else "")+g for j,g in enumerate(segment))
        found.append((idx,value))
    return min(found,default=(4,"-"))


def main():
    texts,seen,chosen=copies.sample()
    targets=sorted({(l,w) for a,b,k,w,i,j in chosen for l in (a,b)})
    pages=defaultdict(list)
    for l in sorted(seen):
        pages[l.split(".")[0]].append(l)
    rng=np.random.default_rng(407)
    ix={}
    for p in sorted({l.split(".")[0] for l,w in targets}):
        lines=pages[p]
        assert len(lines)>1
        numbers=np.arange(len(lines))
        out=rng.permuted(np.tile(numbers,(N,1)),axis=1)
        bad=(out==numbers).any(axis=1)
        while np.any(bad):
            out[bad]=rng.permuted(out[bad],axis=1)
            bad=(out==numbers).any(axis=1)
        for j,l in enumerate(lines):
            ix[l]=out[:,j]
    details=[]
    rows=[]
    for name,book in texts.items():
        totals=np.zeros((5,N),dtype=int)
        obs=np.zeros(5,dtype=int)
        for l,w in targets:
            k,seg=classify(book.get(l,[]),w)
            obs[k]+=1
            parts=pages[l.split(".")[0]]
            choices=np.array([classify(book.get(m,[]),w)[0] for m in parts])
            totals+=choices[ix[l]][None,:]==np.arange(5)[:,None]
            details.append([name,labels[k]]+["-"]*8+[l,"".join(w),seg])
        if name=="ZL":
            assert obs[0]==len(targets)
        for j,v in enumerate(totals):
            row=[name,labels[j],len(targets),obs[j],v.mean(),*np.quantile(v,[.025,.975]),
                 N,sum(v>=obs[j]),sum(v<=obs[j]),"-","-","-"]
            rows.append([round(float(q),5) if isinstance(q,float) else q for q in row])
            print(*rows[-1])
    with (grid.ROOT/"meaning/stack-numbers.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("copy kind targets seen mixed low high tries more less line first signs".split())
        w.writerows(rows+details)
    print(len(rows+details))


if __name__=="__main__":
    main()
