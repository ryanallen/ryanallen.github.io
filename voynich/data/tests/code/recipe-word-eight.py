"""Count matching successors on eight different groups, giving each lead word equal weight."""
import importlib
import sys
import csv
import numpy as np
import grid

languages = importlib.import_module("recipe-word-languages")
german = importlib.import_module("recipe-word-german")
recipes = importlib.import_module("recipe-wide")


def samples(folder):
    yield from languages.sections(folder)
    for kind,src,_,unit,words in german.books():
        if unit=="Columns":
            yield kind,src,1,words
    for path in sorted((grid.ROOT/"sources/corpora/corema").rglob("*.xml")):
        entries = [ws[:40] for ws,n in recipes.recipes(path,True) if len(ws)>=40]
        if len(entries)>=60:
            yield "CoReMA",path.stem,1,entries[:60]
    for src,trial,words in languages.prior.cases():
        if src in ("Prose","Verse"):
            yield "Latin",src,trial,words


def places(entries):
    positions = {}
    for i,words in enumerate(entries):
        for j,w in enumerate(words[:-1]):
            positions.setdefault(w,{}).setdefault(i//4,(i,j))
    return [list(groups.values())[:8] for groups in positions.values() if len(groups)>=8]


def test(entries):
    assert len(entries)==60 and all(len(ws)==40 for ws in entries)
    codes = {w:i for i,w in enumerate(sorted(set(w for ws in entries for w in ws)))}
    x = np.array([[codes[w] for w in ws[1:]] for ws in entries])
    chosen = places(entries)
    if not chosen:
        return [len(codes),0,0,0,0,0,499]
    order = np.vstack((np.arange(60),np.random.default_rng(838).random((499,60)).argsort(axis=1)))
    i,j = np.asarray(chosen).transpose(2,0,1)
    after = x[order[:,i],j]
    a,b = np.triu_indices(8,1)
    hits = (after[:,:,a]==after[:,:,b]).sum(axis=(1,2))
    size = len(chosen)*28
    observed = hits[0]/size
    base = hits[1:].mean()/size
    return [len(codes),len(chosen),size,int(hits[0]),round(base*size,4),
            round(100*(observed-base),5),int((hits[1:]>=hits[0]).sum())]


if __name__=="__main__":
    rows = [[kind,src,num,*test(entries)] for kind,src,num,entries in samples(sys.argv[1])]
    with (grid.ROOT/"meaning/recipe-word-eight.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("kind source run types choices pairs matches expected extra mixes".split())
        wr.writerows(rows)
    for kind in sorted(set(r[0] for r in rows)):
        sub = [r for r in rows if r[0]==kind and r[4]>=5]
        print(kind,len(sub),sum(r[0]==kind for r in rows),sum(r[-1]<=24 for r in sub))
        if sub:
            print(sorted(r[-2] for r in sub)[::max(len(sub)//5,1)])
        for r in sub:
            if kind=="Plants" and r[2]==0 or r[1]=="M325-G1":
                print(*r)
