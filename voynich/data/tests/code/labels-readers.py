"""Do the same labels still match the paragraph in other copies?

    python tools/labels-readers.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import grid
import texts_all as t

near = importlib.import_module("labels-near")


def index(lines):
    names = defaultdict(dict)
    text = defaultdict(set)
    for line in lines:
        if line["sequence"]:
            continue
        page = line["page"]
        ws = grid.words_of(line["body"],False)
        if line["unit"]=="L":
            names[page][line["locus"]] = " ".join(ws)
        if line["unit"]=="P":
            text[page].update(w for w in ws if w.isalpha())
    return names,text


def read(filename,pages):
    path = grid.ROOT/"sources/voynich-nu/data"/filename
    for line in t.working_lines(path,pages):
        p = line[1:].split(".",1)[0]
        assert p in pages
        yield from grid.read_page(p,line,{})


def compare(labs,words,p,locations,original):
    here = sorted({labs[p].get(loc,"Missing") for loc in locations})
    count = sum(original in words[q] for q in words)
    return [" / ".join(here), "Yes" if original in words[p] else "No",count]


def main():
    groups,body,labels = near.sample()
    allpages = {p for p in body if body[p]}
    assert allpages <= t.DEV
    names,words = index(grid.read_voynich())
    others = [index(read(f,allpages)) for f in ("IT2a-n.txt","RF1b-e.txt")]
    rows = []
    for pages in groups.values():
        for p in pages:
            for w in sorted(labels[p] & set(body[p])):
                locs = sorted(loc for loc,label in names[p].items() if label==w)
                assert locs and w in words[p]
                result = [", ".join(locs),w,sum(w in words[q] for q in allpages)]
                for lab,paragraphs in others:
                    result.extend(compare(lab,paragraphs,p,locs,w))
                rows.append(result)
    for lab,paragraphs in [(names,words),*others]:
        print("available paragraphs",sum(bool(paragraphs[p]) for p in allpages),len(allpages))
    print("retained",[sum(r[j]==r[1] and r[j+1]=="Yes" for r in rows) for j in (3,6)])
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/labels-readers.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("line original pages it itmatch itpages rf rfmatch rfpages".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
