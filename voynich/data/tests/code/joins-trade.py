"""Trade an opening with a k word on its own page and allow it to stay put.

    python tools/joins-trade.py sources/corpora
"""
from collections import defaultdict,Counter
import csv
import itertools
import grid


def cases():
    pages=defaultdict(list)
    for r in grid.read_voynich():
        if r["hand"]=="1" and r["section"]=="H" and r["unit"]=="P" and not r["sequence"]:
            pages[r["page"]].append(r)
    for p,lines in sorted(pages.items()):
        body=[(r["locus"],w) for r in lines for w in grid.words_of(r["body"],False)[1:] if w.isalpha()]
        for a,b in zip(lines,lines[1:]):
            x,y=[grid.words_of(r["body"],False) for r in (a,b)]
            if a["end"] or b["start"] or not x or not y or not y[0].isalpha() or y[0][0]!="k":
                continue
            yield p,b["locus"],x[-1][-1],y[0],body


def trade(line,w,body,other):
    options=[(i,k,v) for i,(k,v) in enumerate(body)
             if v.startswith("k") and len(v)==len(w) and (not other or k!=line)]
    candidates=[(-1,line,w)]+options
    matches=[]
    for i,k,v in candidates:
        changed=[w if j==i else a for j,(_,a) in enumerate(body)]
        matches.append(int(v[1:] in changed))
    return options,matches


def main():
    rows=list(cases())
    table=[]
    for other in (False,True):
        for include in (False,True):
            groups=[]
            used=set()
            for p,line,end,w,body in rows:
                if not include and end not in "ny":
                    continue
                opts,hits=trade(line,w,body,other)
                if not other and include:
                    table.append([line,end,w,"Yes" if hits[0] else "No",
                                  ", ".join(f"{v} ({k})" for i,k,v in opts) or "None",
                                  sum(hits),len(hits)])
                if opts:
                    assert p not in used
                    used.add(p)
                    groups.append(hits)
            totals=Counter(sum(c) for c in itertools.product(*groups))
            real=sum(g[0] for g in groups)
            print("Other lines only",other,"all endings",include,len(groups),real,
                  sum(n for k,n in totals.items() if k>=real),sum(totals.values()),totals)
    print(*table,sep="\n")
    with (grid.ROOT/"meaning/joins-trade.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("line ending word short options hit ways".split())
        w.writerows(table)


if __name__=="__main__":
    main()
