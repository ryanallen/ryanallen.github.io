"""Read the selected B pairs with the other transcriptions.

    python tools/stack-copies.py sources/corpora
"""
import csv
import grid
import importlib
import numpy as np
from itertools import product
from collections import defaultdict

rest=importlib.import_module("stack-rest")
mix=rest.shedy.mix
readers=mix.readers


def listings(book,seen):
    entries=[]
    byline=defaultdict(list)
    for loc in sorted(seen):
        line=book.get(loc,[])
        for a,b in zip(line,line[1:]):
            if len(a)==4 and b[:2]==("q","o") and "?" not in a+b:
                byline[loc].append(len(entries))
                entries.append((loc,a,b))
    return entries,byline


def sample():
    names={locs[0].split(".")[0]:locs for name,_,locs in mix.span.original(named=True) if name=="Voynich B"}
    allowed=set(names)
    assert allowed<=readers.reader.t.DEV and allowed<={r["page"] for r in grid.read_tsv(grid.HOLDOUT)
                                                        if r["set"]=="development"}
    pairs=[]
    for label,page,links,p in mix.samples(named=True):
        if label=="Voynich B":
            pairs.extend((names[p][j],names[p][i],int(i-j>1)) for j,i in links)
    seen={l for a,b,d in pairs for l in (a,b)}
    texts={"ZL":readers.load(grid.read_voynich(),seen)}
    for name,path in [("Takahashi","IT2a-n.txt"),("Reference","RF1b-e.txt")]:
        texts[name]=readers.load(readers.reader.read(path,allowed),seen)
    z,ix=listings(texts["ZL"],seen)
    assert len(z)==327
    chosen=[]
    for a,b,d in pairs:
        for i,j in product(ix[a],ix[b]):
            if z[i][1]==z[j][1]:
                chosen.append((a,b,d,z[i][1],i,j))
    assert len(chosen)==57
    return texts,seen,chosen


def main():
    texts,seen,chosen=sample()
    details=[]
    results=[]
    for name,text in texts.items():
        rng=np.random.default_rng(405)
        e,byline=listings(text,seen)
        groups=defaultdict(list)
        words={}
        v=[]
        for i,(l,w,q) in enumerate(e):
            groups[l.split(".")[0],w].append(i)
            v.append(words.setdefault(q,len(words)))
        shuffle=np.tile(v,(2001,1))
        for ids in groups.values():
            if len(ids)>1:
                shuffle[1:,ids]=rng.permuted(shuffle[1:,ids],axis=1)
        for d,label,once in [(0,"Near",False),(1,"Far",False),(0,"Near once",True),(1,"Far once",True)]:
            counted=set()
            kept=miss=multi=total=0
            hits=np.zeros(2001,dtype=int)
            for a,b,k,w,u,z in chosen:
                if d!=k:
                    continue
                if once and (a,b) in counted:
                    continue
                counted.add((a,b))
                total+=1
                miss+=a not in text or b not in text
                choices=[[i for i in byline[l] if e[i][1]==w] for l in (a,b)]
                count=len(choices[0])*len(choices[1])
                kept+=int(count>0)
                multi+=int(count>1)
                same=np.zeros(2001,dtype=bool)
                for i,j in product(*choices):
                    same|=shuffle[:,i]==shuffle[:,j]
                hits+=same
                if not once:
                    continue
                row=[name,label]+["-"]*10+[a,b,"".join(w),count,int(same[0])]
                row.extend([" / ".join("".join(e[i][2]) for i in ids) or "-" for ids in choices])
                details.append(row)
            row=[name,label,total,miss,kept,multi,hits[0],hits[1:].mean(),*np.quantile(hits[1:],[.025,.975]),
                 sum(hits[1:]>=hits[0]),sum(hits[1:]<=hits[0])]
            print(*row)
            results.append(row+["-"]*7)
    print("unique",len(set(r[:4] for r in chosen)),len(set(r[:2] for r in chosen)))
    with (grid.ROOT/"meaning/stack-copies.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book which n missing kept several hits mean low high above below upper lower word chances full first second".split())
        w.writerows(results+details)
    print(len(results+details))


if __name__=="__main__":
    main()
