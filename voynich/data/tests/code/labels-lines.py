"""Do the same labels occur on the same lines in the other copies?

    python tools/labels-lines.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import grid

readers = importlib.import_module("labels-readers")


def rowmap(lines):
    return {r["locus"]:r for r in lines}


def words(row,split=False):
    return grid.words_of(row["body"],split) if row else []


def main():
    groups,body,labels = readers.near.sample()
    pages = {p for group in groups.values() for p in group if labels[p]&set(body[p])}
    lines = [r for r in grid.read_voynich() if r["page"] in pages and not r["sequence"]]
    names,paragraphs = readers.index(lines)
    rows = []
    for name,file in [("Takahashi","IT2a-n.txt"),("Reference","RF1b-e.txt")]:
        other = rowmap(readers.read(file,pages))
        for p in sorted(pages):
            keep = labels[p]&paragraphs[p]
            counts = defaultdict(int)
            for word in sorted(labels[p]):
                locs = [k for k,label in names[p].items() if label==word]
                assert locs
                exact = any(words(other.get(k))==[word] for k in locs)
                group = "matched" if word in keep else "other"
                counts[group] += 1
                counts[group+"diff"] += not exact
                if word not in keep:
                    continue
                places = [r for r in lines if r["unit"]=="P" and r["page"]==p and word in words(r)]
                for first in (False,True):
                    target = [r["locus"] for r in places if r["start"] or not first]
                    if not target:
                        continue
                    hits = [k for k in target if word in words(other.get(k))]
                    alt = [k for k in target if word in words(other.get(k),True)]
                    prefix = "initial" if first else "line"
                    counts[prefix] += 1
                    counts[prefix+"both"] += int(exact and bool(hits))
                    counts[prefix+"split"] += int(exact and bool(alt))
                    if not exact or not hits:
                        print(name,p,word,prefix,"label",exact,"lines",target,"same",hits,"split",alt)
            rows.append([name,p,*[counts[k] for k in
                "matched matcheddiff other otherdiff lineboth linesplit initial initialboth initialsplit".split()]])
        print(name,list(map(sum,zip(*(r[2:] for r in rows if r[0]==name)))))
    with (grid.ROOT/"meaning/labels-lines.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book page hits diff other changed line split starts same separate".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
