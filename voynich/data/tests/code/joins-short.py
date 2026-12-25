"""Which opening words recur without k, on the same page or in the same hand?

    python tools/joins-short.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
import importlib
import grid

nine=importlib.import_module("joins-nine")


def test(name,items,body,local):
    whole=short=total=0
    hist=Counter({0:1})
    for p,w in items:
        freq=body[p if local else "all"]
        pool={a:n for a,n in freq.items() if a.startswith("k") and len(a)==len(w)}
        n=sum(pool.values())
        if not n:
            continue
        good=sum(v for a,v in pool.items() if freq[a[1:]])
        whole+=freq[w]>0
        short+=freq[w[1:]]>0
        total+=1
        next_hist=Counter()
        for x,count in hist.items():
            next_hist[x]+=count*(n-good)
            next_hist[x+1]+=count*good
        hist=next_hist
    avg=sum(x*v for x,v in hist.items())/sum(hist.values())
    luck=sum(v for x,v in hist.items() if x>=short)/sum(hist.values())
    return [name,"Page" if local else "Hand",len(items),total,whole,short,round(avg,3),round(100*luck,4)]


def main():
    pages=defaultdict(list)
    for r in grid.read_voynich():
        if r["hand"]=="1" and r["section"]=="H" and r["unit"]=="P" and not r["sequence"]:
            pages[r["page"]].append(r)
    cp={r["locus"]:grid.words_of(r["body"],False) for ls in pages.values() for r in ls}
    body=defaultdict(Counter)
    for loc,ws in cp.items():
        for w in ws[1:]:
            if w.isalpha():
                body[loc.split(".")[0]][w]+=1
                body["all"][w]+=1
    disputed={r["line"] for r in grid.read_tsv(grid.ROOT/"meaning/joins-nine.tsv")
              if len({r["zl"],r["it"],r["rf"]})>1}
    first,agreed,unique,other=[],[],[],[]
    seen=set()
    for p,lines in sorted(pages.items()):
        for a,b in zip(lines,lines[1:]):
            x,y=cp[a["locus"]],cp[b["locus"]]
            if a["end"] or b["start"] or not x or not y or not y[0].startswith("k") or not y[0].isalpha():
                continue
            item=(p,y[0])
            if x[-1][-1] not in "ny":
                other.append(item)
                continue
            first.append(item)
            if b["locus"] not in disputed:
                agreed.append(item)
                if y[0] not in seen:
                    unique.append(item)
                    seen.add(y[0])
    assert [len(g) for g in (first,agreed,unique)]==[9,8,7]
    rows=[test(label,data,body,local) for label,data in [("After n or y",first),
          ("All three agree",agreed),("One per spelling",unique),("Other endings",other)]
          for local in [False,True]]
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/joins-short.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("kind where count usable whole short expected chance".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
