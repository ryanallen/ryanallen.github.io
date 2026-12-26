"""Pick words outside both bundles to be compared on plant pages."""
from collections import Counter
import csv
from itertools import combinations
import importlib
import numpy as np
import grid

words = importlib.import_module("plant-sheet-words")
keys = "ABCDFGOQ"


def compare(pages,names):
    omit,vocab,whole,_,_ = words.contributions(pages,names)
    sheets = list(dict.fromkeys(names[p] for p in pages))
    assert "".join(dict.fromkeys(k[0] for k in sheets))=="ABCDEFGOQ"
    a = np.array([np.mean(whole[[s[0]==c for s in sheets]],axis=0) for c in keys])
    order = np.array([list(left)+sorted(set(range(8))-set(left)) for left in combinations(range(8),4)])
    assert len(order)==70 and list(order[0])==list(range(8))
    scores = []
    picked = Counter()
    for i in range(4):
        for j in range(4,8):
            train = a[np.delete(order[:,:4],i,axis=1)].mean(axis=1)-a[np.delete(order[:,4:],j-4,axis=1)].mean(axis=1)
            ids = np.argsort(-train.round(10),axis=1,kind="stable")[:,:5]
            assert (np.take_along_axis(train,ids,axis=1)>0).all()
            test = a[order[:,i]]-a[order[:,j]]
            scores.append(np.take_along_axis(test,ids,axis=1).sum(axis=1))
            picked.update(vocab[k] for k in ids[0])
    matrix = np.array(scores).T
    avg = matrix.mean(axis=1)
    wins = (matrix>1e-10).sum(axis=1)+0.5*(abs(matrix)<=1e-10).sum(axis=1)
    top = sorted(picked,key=lambda w:(-picked[w],w))[:5]
    return [omit,round(avg[0],6),wins[0],int((avg>=avg[0]-1e-10).sum()),
            int((wins>=wins[0]).sum())," ".join(top)," ".join(str(picked[w]) for w in top)]


if __name__=="__main__":
    data = [[src,seed,*compare(pages,names)] for src,seed,pages,names in words.pairs.prior.inputs()]
    with (grid.ROOT/"meaning/plant-bundle-test.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial omit average wins tail equal words counts".split())
        wr.writerows(data)
    for row in data[:3]:
        print(*row)
    print("as high",*[sum(r[i]>=data[0][i] for r in data[3:]) for i in (3,4)])
