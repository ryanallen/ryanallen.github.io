"""Score judgments of the bottom stroke with the readings hidden.

    python tools/rs-foot.py sources/corpora
"""
import csv
import grid
from math import comb
import importlib,random,json

from collections import defaultdict,Counter
boxes=importlib.import_module("stack-boxes")
rs=importlib.import_module("rs-endings")
working={r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development" and r["page"] not in {"f58v","f50r","f34r","f55r","f89r2","f8v","f67r2","f86v3","f108r"}}
pages=list(grid.read_tsv(grid.ROOT/"pages/text-pages.tsv"))
allowed={k for k in working if [p["page"] for p in pages if k in p["images"].split(";")]==[k] and any(p["page"]==k and p["images"]==k for p in pages)}
files={p.name.split('-',1)[1][:-4]:p for p in (grid.ROOT/"sources/yale/pages").glob("*.jpg") if '-' in p.name}
manifest=json.loads((grid.ROOT/"sources/yale/manifest.json").read_text(encoding="utf8"))["items"]
allowed={k for k in allowed if k in files and manifest[int(files[k].name.split('-')[0])-1]['label']['none']==[k[1:]]}
allowed &= rs.readers.t.DEV
coord=boxes.boxes(allowed)
other = [{r["locus"]:grid.words_of(r["body"],False) for r in rs.readers.read(f,allowed) if r["unit"]=="P"} for f in ("IT2a-n.txt","RF1b-e.txt")]
by=defaultdict(lambda:defaultdict(list))
for row in grid.read_voynich():
    k,p=row['locus'],row['page']
    if row['unit']!='P' or row['sequence'] or p not in allowed: continue
    lines=[grid.words_of(row['body'],False)]+[d.get(k,[]) for d in other]
    if len(set(map(len,lines)))!=1: continue
    for i,(a,b,c) in enumerate(zip(*lines),1):
        if a==b==c and len(a)>1 and a.isalpha() and a[-1] in "rs":
            box=coord[p].get((k,i))
            if box and box[0]==a:
                by[row['hand'],a[:-1]][a[-1]].append((p,k,i,box[1],box[2],round(box[3]),a))

def sample():
    rng=random.Random(238)
    pairs=[]
    for (h,w),v in sorted(by.items()):
        if h not in '123': continue
        for key in "rs":rng.shuffle(v[key])
        pairs.extend((h,a,b) for a,b in zip(v['r'],v['s']))
    order=[v for h,a,b in pairs for v in (a,b)]
    order+=rng.sample(order,18)
    rng.shuffle(order)
    return pairs,order

grades = (
    "duududududduuxdudxdduuudduuuuuddudux"
    "udduddxxudduduuudxuuddduxudududduudu"
    "xdduuduuududxududduxuudxdudddudduudu"
    "dduuddxduudduuududuxuduxuuuuduududuu"
)


def main():
    pairs,order=sample()
    assert len(order)==len(grades)==144 and len(set(order))==126
    views=defaultdict(list)
    for i,(v,g) in enumerate(zip(order,grades),1):
        views[v].append((i,g))
    print("Second look",Counter(q[0][1]+q[1][1] for q in views.values() if len(q)>1))
    def show(v):
        p,k,i,x0,x1,y,w=v
        labels={"d":"Down","u":"Up","x":"Unclear"}
        return [w,f"{k} word {i}",f"{x1}, {y}"," / ".join(str(j) for j,g in views[v]),
                " / ".join(labels[g] for j,g in views[v])]
    with (grid.ROOT/"meaning/rs-foot.tsv").open("w",encoding="utf8",newline="") as out:
        writer=csv.writer(out,delimiter="\t",lineterminator="\n")
        writer.writerow("hand rword rloc rxy rspot rgrade sword sloc sxy sspot sgrade".split())
        for h,a,b in pairs:
            writer.writerow([h,*show(a),*show(b)])
    for hands in ["1","2","3","123"]:
        c=Counter(views[a][0][1]+views[b][0][1] for h,a,b in pairs if h in hands)
        n=c["du"]+c["ud"]
        print(hands,c,"one-sided",sum(comb(n,i) for i in range(c["du"],n+1))/2**n)


if __name__=="__main__":
    main()
