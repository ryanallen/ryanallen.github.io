"""Compare six-sign matches anywhere with those near the same position.

    python tools/stack-side.py sources/corpora

Use the line width limits and internal word starts of stack-span.py.
Each eligible pair of starts counts as one opportunity to match.
"""
from collections import defaultdict
import csv
import grid
import importlib
import random

span=importlib.import_module("stack-span")


def copies():
    for label in ("Independent","Straight","One word over","Shared choice"):
        rng=random.Random(223)
        for page in range(100):
            rows=[]
            known={}
            for i in range(24):
                words=["".join(rng.choices("abcdef",k=5)) for _ in range(8)]
                if i%2==0:
                    a=rng.randint(2,3)
                    offset=rng.choice((-1,1))
                    pool=["".join(rng.choices("abcdef",k=5)) for _ in range(2)]
                    if label=="Shared choice":
                        words[a:a+2]=pool
                else:
                    b=a+(0 if label=="Straight" else offset)
                    if label!="Independent":
                        words[b:b+2]=pool if label=="Shared choice" else prev[a:a+2]
                        known[i-1,i]=(a,b)
                prev=words
                spots=[(w,k,x,i) for k,(w,first,x) in enumerate(span.ruler.places(words,rng))]
                rows.append((44.2-spots[0][2],spots))
            yield label,rows,known


def page(rows,known):
    out=defaultdict(lambda:[0]*7)
    for i,b in enumerate(rows):
        if b is None:
            continue
        for j in range(max(0,i-5),i):
            a=rows[j]
            if a is None or abs(a[0]-b[0])>3:
                continue
            stats=[1,0,0,0,0,0,0]
            for run,k,x,y in a[1]:
                if k==0:
                    continue
                for v,t,u,z in b[1]:
                    if t==0 or y>=z:
                        continue
                    stats[1]+=1
                    if run==v:
                        stats[2]+=1
                        stats[3]+=abs(x-u)<=1
                        if known.get((j,i))==(k,t):
                            stats[5]+=1
                            stats[6]+=abs(x-u)<=1
            stats[4]=int(stats[2]>0)
            for limit in (1,3):
                if abs(a[0]-b[0])<=limit:
                    key=(limit,"Adjacent" if i-j==1 else "Two to five")
                    out[key]=[x+y for x,y in zip(out[key],stats)]
    return out


def other(source):
    for name,rows in source():
        yield name,[None if row is None else (row[0],[(w,int(not first),x,y) for w,first,x,y in row[1]]) for row in rows],{}


def main():
    previous={(r["book"],int(r["limit"]),r["rows"]):[int(r[k]) for k in ("pairs","inner","aligned")]
              for r in grid.read_tsv(grid.ROOT/"meaning/stack-span.tsv")}
    result=[]
    for batch in (copies(),other(span.invented),other(span.original)):
        book=defaultdict(lambda:[0]*7)
        for label,rows,known in batch:
            for (limit,dist),v in page(rows,known).items():
                key=(label,limit,dist)
                book[key]=[x+y for x,y in zip(book[key],v)]
        for key,v in sorted(book.items()):
            if key in previous:
                assert [v[0],v[2],v[3]]==previous[key]
            elif key[0]!="Independent" and key[2]=="Adjacent":
                assert v[5]==1200
            row=[*key,*v,round(10000*v[2]/v[1],3)]
            result.append(row)
            if key[1]==3:
                print(*row,flush=True)
    with (grid.ROOT/"meaning/stack-side.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book limit distance lines places matches aligned any known caught rate".split())
        w.writerows(result)
    print(len(result))


if __name__=="__main__":
    main()
