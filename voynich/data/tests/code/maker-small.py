"""Remove choices touching a one-letter word at either possible break.

    python tools/maker-small.py sources/corpora SCRATCH
"""
import csv
import grid
import html
import importlib
import numpy as np
from pathlib import Path
import re
from statistics import median
import sys
import unicodedata

sizes=importlib.import_module("maker-sizes")
columns=sizes.columns


def boundaries(book,pages):
    path=grid.ROOT/"sources/corpora/rem"/(book+".xml")
    raw=path.read_text(encoding="utf8")
    words=[]
    pos={}
    for i,w in re.findall(r'<tok_dipl id="(\w+)"[^>]*utf="([^"]*)"', raw):
        pos[i]=len(words)
        letters=unicodedata.normalize("NFD",html.unescape(w).lower())
        words.append((i.rsplit("_d",1)[0],"".join(c for c in letters if c.isalpha())))
    lines={}
    for n,span in re.findall(r'<line [^>]*id="l(\d+)"[^>]*range="([^"]+)"',raw):
        lo,hi=span.split("..")[0],span.split("..")[-1]
        if lo in pos and hi in pos:
            lines[int(n)]=[(i,w) for i,w in words[pos[lo]:pos[hi]+1] if w]
    selected=[]
    for a,b in re.findall(r'<column [^>]*range="l(\d+)\.\.l(\d+)"',raw):
        ids=range(int(a),int(b)+1)
        if 8<=len(ids)<=60 and all(i in lines for i in ids):
            selected.append([lines[i] for i in ids if lines[i]])
    selected=selected[:68]
    assert pages==[[[w for _,w in row] for row in p] for p in selected]
    joined={item.split('"')[1] for item in re.findall(r'<token id="[^"]+".*?</token>',raw,re.S)
            if item.count("<tok_dipl ")>1 and item.count("<tok_anno ")==1}
    return sum(len(row)>1 and len(row[0][1])==1 and row[0][0]==row[1][0] and row[0][0] in joined
               for page in selected for row in page)


def result(group,book,pages,seed):
    layouts=[]
    words=[]
    for page in pages:
        layout=columns.layout(page,False,None)
        layouts.append((len(words),layout))
        words.extend(layout[0])
    cases=sizes.locations(layouts,seed)
    starts=np.unique([w[0] for w in words],return_inverse=True)[1][None,:]
    ends=np.unique([w[-1] for w in words],return_inverse=True)[1][None,:]
    n=np.array(list(map(len,words)))
    near=np.minimum(n[cases[:,1:]],n[cases[:,1:]-1])
    kept=cases[(near>1).all(axis=1)]
    lines=[line for page in pages for line in page]
    joint=boundaries(book,pages) if group.startswith("German") else "-"
    return [group,book,len(lines),sum(len(l[0])==1 for l in lines),joint,
            sum(len(l[-1])==1 for l in lines),len(cases),len(kept),
            *[round(float(sizes.score(starts,ends,c)[0]),4) if len(c) else "None" for c in (cases,kept)]]


def main():
    ref={(r["text"],r["book"]):float(r["actual"]) for r in grid.read_tsv(grid.ROOT/"meaning/maker-sizes.tsv")}
    rows=[]
    for i,(g,b,p) in enumerate(columns.samples(Path(sys.argv[2]))):
        r=result(g,b,p,299+i)
        assert r[-2]==ref[g,b]
        rows.append(r)
        if b=="ZL" or g=="German verse":
            print(*r)
    for g in sorted({r[0] for r in rows}):
        block=[r for r in rows if r[0]==g]
        print(g,len(block),[sum(r[i] for r in block if r[i]!="-") for i in range(2,8)],
              [median(r[j] for r in block if r[j]!="None") for j in (8,9)])
    with (grid.ROOT/"meaning/maker-small.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("text book lines initial joined last trials kept before after".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
