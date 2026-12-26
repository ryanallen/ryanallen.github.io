"""Pair Penn LJS 419 notes and drawings using named parts and colors."""
import csv
import importlib
import random
import re
from collections import defaultdict

import grid

leaf = importlib.import_module("plant-italian-leaf")
names = "root stem leaf flower fruit seed bulb thorn red blue yellow green black white brown pink purple".split()
forms = {w:w for w in names}
forms.update({w+"s":w for w in names[:8] if w!="leaf"})
forms.update(leaves="leaf",berry="fruit",berries="fruit")


def terms(text):
    return {forms[w] for w in re.findall("[a-z]+",text.lower()) if w in forms}


def inputs():
    folder = grid.ROOT/"erbario"
    drawings = {r["id"]:r for r in grid.read_tsv(folder/"erbario.tsv")}
    lines = defaultdict(list)
    for r in grid.read_tsv(folder/"erbario-text.tsv"):
        if r["line"].isdigit():
            lines[r["of"]].append(r)
    for key,*_ in leaf.rows():
        p = drawings[key]
        yield key,terms(" ".join(p[c] for c in "root stem leaves flower fruit".split())),lines[key]


def rows():
    data = list(inputs())
    n = len(data)
    assert n==42
    notes = [terms(" ".join(r["english"] for r in lines)) for _,_,lines in data]
    scores = [[len(note & p) for _,p,_ in data] for note in notes]
    for i,(key,p,lines) in enumerate(data):
        show = lambda s:" ".join(sorted(s)) or "-"
        a = scores[i]
        for r in lines:
            if terms(r["english"]) & p:
                print(key,r["line"],r["transcription"],r["english"])
        yield [key,show(p),show(notes[i]),show(notes[i]&p),a[i],sum(a)-a[i],max(a),a.count(max(a))]
    true = sum(a[i] for i,a in enumerate(scores))
    for size in (42,7):
        rng = random.Random(773)
        total = sum(sum(a[i//size*size:i//size*size+size]) for i,a in enumerate(scores))
        blocks = [list(range(i,i+size)) for i in range(0,n,size)]
        tail = 0
        for _ in range(9999):
            for b in blocks:
                rng.shuffle(b)
            value = sum(a[j] for a,j in zip(scores,sum(blocks,[])))
            tail += value>=true
        print(size,true,total/size,tail,(1+tail)/10000)


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-note-pairs.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("plant picture note shared points wrong best tied".split())
        wr.writerows(data)
    print("any match, unique first, shared first",sum(r[4]>0 for r in data),
          [r[0] for r in data if r[4]==r[6] and r[7]==1],
          sum(r[4]==r[6] and r[7]>1 for r in data))
    print("no words",sum(r[2]=="-" for r in data))
