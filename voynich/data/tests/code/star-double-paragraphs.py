"""Keep paragraph membership and leave whole sheets out when checking qokeey."""
from collections import defaultdict
import csv
import importlib

import grid

sites = importlib.import_module("star-double-sites")


def paragraphs():
    t,w,_ = sites.other.around.warm.long.layout()
    group = {}
    for p,ls in zip(t["pages"],t["lines"],strict=True):
        if p[4]!="stars":
            continue
        start = True
        for n,ps,pe,g,l in ls:
            if start or ps:
                heading = l
            group[l] = heading
            start = bool(pe)
    return group


def rows():
    group = paragraphs()
    u = sites.word
    for key,space,pages,sheets,missing in sites.sources():
        for drop in ["-",*sorted(set(sheets.values()))]:
            units = {k:defaultdict(list) for k in ["Page","Paragraph","Line"]}
            cases = set()
            around = []
            for p,parts in sorted(pages.items()):
                if sheets[p]==drop:
                    continue
                for l,i,a in parts:
                    units["Page"][p].append(a)
                    units["Paragraph"][group[l]].append(a)
                    units["Line"][l,i].append(a)
                    for j in range(len(a)-1):
                        if a[j:j+2]==[u,u]:
                            cases.add(group[l])
                            before = a[j-1] if j else "-"
                            after = a[j+2] if j+2<len(a) else "-"
                            around.append(f"{l} {before} {after}")
            for method,d in units.items():
                n,ex,low,high,both,_ = sites.other.place.count(list(d.values()),u)
                assert n==len(around)
                yield [key,space,drop,method,len(cases),n,ex,high,both,
                       " / ".join(around) if drop=="-" and method=="Paragraph" else "-"]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-double-paragraphs.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces drop mix paragraphs doubles expected high both beside".split())
        wr.writerows(data)
    print(len(data))
    for r in data:
        if r[2]=="-" and r[3]=="Paragraph":
            print(r if r[0]=="ZL" and r[1]=="Closed" else r[:9])
        if r[:2]==["ZL","Closed"] and r[3]=="Page":
            print(r[:9])
