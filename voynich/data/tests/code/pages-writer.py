"""Compare page favorites in the browser writer and its own shuffled words."""
import collections
import csv
import grid
import numpy as np
import importlib
fill=importlib.import_module('pages-fill')
meta, words = fill.paras.faces.src.sample()
selected = [(sheet,g,ps) for sheet,g,ps,_ in fill.paras.faces.sample() if sheet!='F1']
use = {p for _,_,ps in selected for p in ps}
assert use <= set(meta)
def fake(path):
    pages = collections.defaultdict(list)
    with path.open('rb') as fp:
        allowed = tuple(('<'+p+'.').encode() for p in sorted(use))
        for raw in fp:
            if not raw.startswith(allowed):
                continue
            line = raw.decode('utf8').strip()
            k = line[1:].partition('.')[0]
            for row in grid.read_page(k, line, {}):
                if row['unit']=='P' and not row['sequence']:
                    pages[k].extend(w for w in grid.words_of(row['body'],False) if w.isalpha())
    return pages
path = grid.ROOT/'sources/controls/web-fakes'


def sample():
    groups = collections.defaultdict(list)
    for _, section, pages in selected:
        label = {"H": "Plant "+meta[pages[0]][0], "B": "Baths", "S": "Stars"}[section]
        groups[label].append(pages)
    return groups


def scores(sheets, pages, rng, keep):
    ids = {}
    data = [np.array([ids.setdefault(w,len(ids)) for w in pages[p]]) for sheet in sheets for p in sheet]
    runs = 1 if keep == 1 else 50
    assert all(len(x)>=35 for x in data)
    pool = np.concatenate(data)
    draws = np.tile(pool,(runs,1))
    if keep < 1:
        for row in draws:
            moved = rng.random(len(pool)) >= keep
            row[moved] = rng.permutation(row[moved])
            assert np.array_equal(np.bincount(row), np.bincount(pool))
    cuts = np.cumsum(list(map(len, data)))[:-1]
    rows = np.split(draws,cuts,axis=1)
    values = np.mean([fill.scores(rows[i:i+4],len(ids)) for i in range(0,len(rows),4)],axis=0)
    absent = np.ones((runs,len(ids)))
    for row in rows:
        absent *= 1 - fill.profile(row,len(ids)).toarray()
    types = (1-absent).sum(axis=1)
    assert np.all(types<=35*len(rows)+1e-6)
    return np.r_[values.mean(axis=0), types.mean()]


def rows():
    groups = sample()
    rng = np.random.default_rng(508)
    for i in range(-1,16):
        pages = words if i<0 else fake(path/f'web_{i}.txt')
        assert set(pages)>=use
        for name,sheets in sorted(groups.items()):
            for label,keep in ([("Book",1)] if i<0 else [("Writer",1),("Keep 40%",.4),("Mix all",0)]):
                shared, lead, repeats, types = scores(sheets,pages,rng,keep)
                yield [name,label,i+1,len(sheets),1 if keep==1 else 50,
                       *[round(v,5) for v in (repeats, shared, lead, types)]]


if __name__ == "__main__":
    assert len(use)==104 and len(selected)==26
    data = list(rows())
    with (grid.ROOT/"meaning/pages-writer.tsv").open("w",encoding="utf8",newline="") as out:
        wr = csv.writer(out,delimiter="\t",lineterminator="\n")
        wr.writerow("group method number sheets runs repeats shared lead types".split())
        wr.writerows(data)
    for name,rule in sorted(set(tuple(row[:2]) for row in data)):
        v = np.array([r[5:] for r in data if r[:2]==[name,rule]])
        print(name,rule,v.mean(axis=0).round(3),v.min(axis=0).round(2),v.max(axis=0).round(2))
