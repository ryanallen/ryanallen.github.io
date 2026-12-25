"""Check the source of changed counts on three selected pages and vary spaces.

    python tools/rs-lines.py sources/corpora

No attempt is made to interpret extended signs as plain letters.
"""
from collections import Counter,defaultdict
import csv
import grid
import importlib

pages=importlib.import_module("rs-pages")
readers=pages.readers

notes={
    "f104v.17":"or with ain or apart",
    "f104v.22":"sheor or sheos",
    "f104v.24":"cheor or che@221r",
    "f104v.27":"shor or sho then r",
    "f104v.32":"or with ain or apart",
    "f104v.38":"or with aiin or apart and @221r",
    "f104v.9":"cheor or che@221r",
    "f20v.11":"chory or chor then y",
    "f20v.4":"or or o@243",
    "f20v.5":"shor or shos",
    "f90r1.3":"okar or okor",
    "f90r1.4":"talchor or tolchor and a space",
    "f90r1.6":"second qokeos or qokeor",
}


def pile(lines,split):
    out=defaultdict(Counter)
    for loc,body in lines.items():
        p=loc.split(".")[0]
        out[p].update(pages.filter_words(grid.words_of(body,split)))
    return out


def show(words):
    return " ".join(words) or "-"


def main():
    small={"x.1":"or,ain.sho,r.os.che@221r"}
    assert pile(small,False)["x"]==Counter(["shor","os"])
    assert pile(small,True)["x"]==Counter(["or","os"])
    assert pages.count(Counter(["or","os"]))[2]==1
    assert pages.count(Counter(["or","or"]))[2]==0
    sources=[grid.read_voynich(),readers.read("IT2a-n.txt",readers.t.DEV),readers.read("RF1b-e.txt",readers.t.DEV)]
    labels=["Zandbergen and Landini","Takahashi","Reference"]
    books=[{r["locus"]:r["body"] for r in src if r["unit"]=="P" and not r["sequence"]} for src in sources]
    selected={"f20v","f104v","f90r1"}
    rows=[]
    seen=set()
    for loc in sorted(set().union(*(d.keys() for d in books))):
        if loc.split(".")[0] not in selected:
            continue
        values=[show(w for w in grid.words_of(d.get(loc,""),False) if w.isalpha() and w.endswith(("or","os"))) for d in books]
        if len(set(values))>1:
            rows.append([loc,notes[loc],*values,"-","-","-","-"])
            seen.add(loc)
    assert seen==set(notes)
    for split in (False,True):
        for i,(label,d) in enumerate(zip(labels,books)):
            data=pile(d,split)
            for name in ("All",*sorted(selected)):
                part=data.values() if name=="All" else [data[name]]
                hits=sum(pages.count(c)[2] for c in part)
                expected=sum(pages.count(c)[3] for c in part)
                if name=="All" and not split:
                    assert hits==[49,54,46][i]
                rows.append([name,"Split" if split else "Join","-","-","-",label,hits,
                             round(expected,5),round(hits-expected,5)])
                print(*rows[-1])
    with (grid.ROOT/"meaning/rs-lines.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("page note zl it rf copy mixed expected difference".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
