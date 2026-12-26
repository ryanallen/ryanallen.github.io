"""Test the effect of leaving out a family list without moving the other words."""
import csv
import importlib
from functools import lru_cache
from itertools import groupby
from pathlib import Path
import re
import sys
import unicodedata

import numpy as np
import grid
import texts_all

pair = importlib.import_module("pair-order")


def sample(path):
    verses = re.findall(r"""<seg id=.b\.(\w+)(\.[^"' >]+)[^>]*>([^<]*)<""",path.read_text(encoding="utf8",errors="replace"))
    start = next((i for i,v in enumerate(verses) if v[0]=="MAR"),0)
    words, omitted = [], []
    for book,ref,text in verses[start:]:
        s = unicodedata.normalize("NFC",text).lower()
        part = "".join(c if unicodedata.category(c)[0] in "LM" else " " for c in s).split()
        inside = book=="LUK" and bool(re.fullmatch(r"\.3\.(2[3-9]|3[0-8])",ref))
        words.extend(part)
        omitted.extend([inside]*len(part))
        if len(words)>=12002:
            break
    return words[6001:12002], np.flatnonzero(omitted[6001:12002])


def exam(w):
    blocks = []
    base = 0
    for p,g in groupby(w,key=lambda k:k[0]):
        keys = list(g)
        blocks.append((base,base+len(keys),keys))
        base += len(keys)
    assert len(blocks)==78 and base==6001

    @lru_cache(None)
    def one(i,a,b):
        keys = blocks[i][2]
        if b>a:
            keys = keys[:a]+keys[b:]
        if len(keys)<2:
            return 0,0
        edge = np.array([j for j,(p,l,n) in enumerate(keys[:-1]) if keys[j+1]==(p,l,n+1)],dtype=int)
        v = np.unique([w[k] for k in keys],return_inverse=True)[1]
        return int(pair.count(v[None,:],edge)[0,1:].sum()),sum(pair.exact(v,edge))

    def score(start=0,size=0):
        total, mean = 0,0
        for i,(a,b,_) in enumerate(blocks):
            x,y = one(i,max(0,start-a),min(start+size,b)-a) if a<start+size and b>start else one(i,0,0)
            total += x
            mean += y
        return total,mean,total-mean
    return score


def rows():
    t,w,s = pair.long.layout()
    t,w,s = pair.warm.subset(t,"Plants",w,s)
    calc = exam(w)
    assert calc()[0]==19 and abs(calc()[1]-13.02605)<.00001
    fake = exam(pair.warm.generate(t,546000,"Usual",w,pair.warm.display_code(pair.long.node)))
    assert fake()[0]==22
    folder = Path(sys.argv[1])
    original = texts_all.bible(folder)
    paths = {f.stem:f for f in (folder/"bible/x").rglob("*.xml")}
    with (grid.ROOT/"meaning/pair-bible.tsv").open(encoding="utf8") as f:
        data = list(csv.DictReader(f,delimiter="\t"))[1:]
    for r in data:
        name = r["name"]
        vals, drop = sample(paths[name])
        assert vals==[x for p in original["Bible, "+name] for line in p for x in line][6001:12002], name
        if not len(drop):
            assert float(r["excess"])>0
            continue
        assert np.all(np.diff(drop)==1), name
        text = exam(dict(zip(w,vals,strict=True)))
        assert abs(text()[2]-float(r["excess"]))<.00001
        first,n = int(drop[0]),len(drop)
        seed = int(r["seed"])+1000
        holes = np.random.default_rng(seed).integers(0,6002-n,1000)
        for kind,measure in (("Translation",text),("Plants",calc),("Usual fake",fake)):
            if kind!="Translation" and float(r["excess"])>0:
                continue
            removed = measure(first,n)
            trial = np.array([measure(int(j),n)[2] for j in holes]) if float(r["excess"])<0 else None
            yield [name,kind,first+1,n,*measure(),*removed,
                   str(round(float(np.median(trial)),4)) if trial is not None else "-",
                   str(int((trial>=removed[2]-1e-8).sum())) if trial is not None else "-"]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/pair-list.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("name kind first size hits expected excess left chance gap median high".split())
        for row in data:
            wr.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    print(len(data))
    for r in data:
        if r[1]=="Translation":
            print(r[0], r[3], round(r[6],1),round(r[9],1),r[-1])
