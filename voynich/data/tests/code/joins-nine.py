"""Are the nine joins at the same line breaks, and do the opening words recur without k?

    python tools/joins-nine.py sources/corpora
"""
from collections import Counter,defaultdict
import csv
import importlib
import grid

study=importlib.import_module("joins-k")


def cases(lines,copy):
    out={}
    for r,s in zip(lines,lines[1:]):
        a,b=copy.get(r["locus"],[]),copy.get(s["locus"],[])
        if a and b and not r["end"] and not s["start"] and a[-1][-1] in "ny" and b[0][0]=="k":
            out[s["locus"]]=(a[-1],b[0])
    return out


def main():
    pages=defaultdict(list)
    for r in grid.read_voynich():
        if r["hand"]=="1" and r["section"]=="H" and r["unit"]=="P" and not r["sequence"]:
            pages[r["page"]].append(r)
    rows=sum(pages.values(),[])
    copies=[{r["locus"]:grid.words_of(r["body"],False) for r in lines
             if r["unit"]=="P" and not r["sequence"]} for lines in
            [rows,*[study.readers.read(f,set(pages)) for f in ("IT2a-n.txt","RF1b-e.txt")]]]
    examples=[{k:v for lines in pages.values() for k,v in cases(lines,copy).items()} for copy in copies]
    print("Shared locations",len(set.intersection(*(set(e) for e in examples))))
    print("Same words",sum(all(e.get(k)==v for e in examples) for k,v in examples[0].items()))
    body=Counter(w for words in copies[0].values() for w in words[1:] if w.isalpha())
    groups=defaultdict(list)
    for w,n in body.items():
        if w.startswith("k"):
            groups[len(w)].extend([w]*n)
    result=[]
    for k in sorted(set.union(*(set(e) for e in examples))):
        label=[" ".join(e[k]) if k in e else "Missing" for e in examples]
        if k not in examples[0]:
            result.append([k,*label,*(["Missing"]*5)])
            continue
        a,b=examples[0][k]
        pool=groups[len(b)]
        result.append([k,*label,b[1:],body[b[1:]],body[b],len(pool),sum(body[w[1:]]>0 for w in pool)])
    hist=Counter({0:1})
    caught=0
    for row in result:
        if row[4]=="Missing" or not row[-2]:
            continue
        caught+=row[5]>0
        total,good=row[-2:]
        next_hist=Counter()
        for x,n in hist.items():
            next_hist[x]+=n*(total-good)
            next_hist[x+1]+=n*good
        hist=next_hist
    print(*result,sep="\n")
    print(caught,sum(k*n for k,n in hist.items())/sum(hist.values()),
          sum(n for k,n in hist.items() if k>=caught)/sum(hist.values()))
    with (grid.ROOT/"meaning/joins-nine.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("line zl it rf shorter count whole pool matches".split())
        w.writerows(result)


if __name__=="__main__":
    main()
