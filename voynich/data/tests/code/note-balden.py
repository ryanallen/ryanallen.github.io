"""Compare two proposals for the start of a German instruction."""
from collections import Counter
import csv
import importlib
import random
import re

cure = importlib.import_module("note-one-cure")
verb = re.compile(r"[bp]ro[bpv][iy]e?re?n")
soon = re.compile(r"[bp]al[dt](?:e|en)?")
terms = {w:re.compile(w) for w in ("palden","balden","palsen","balsam")}
terms.update(Soon=soon,Balm=cure.BALM)
take = re.compile(r"n[iy]mm?")


def files(collection,folder):
    for p in sorted((cure.SOURCES/folder).rglob("*.xml")):
        if collection=="ReM":
            with p.open("rb") as stream:
                stream.seek(-140,2)
                if b"</text>" not in stream.read():
                    print("incomplete",p.name)
                    continue
        yield p


def count(collection,folder):
    names = list(files(collection,folder))
    forms, before = Counter(),Counter()
    totals = {t:Counter() for t in terms}
    rng = random.Random(580)
    verbs = then = so = 0
    joined = {t:re.compile(f"(?:{pat.pattern})(?:{verb.pattern})") for t,pat in terms.items()}
    for p in names:
        book = cure.words(p,collection)
        assert book
        positions = [i for i,w in enumerate(book) if verb.fullmatch(w)]
        verbs += len(positions)
        forms.update(book[i] for i in positions)
        before.update(book[i-1] for i in positions if i)
        for i in positions:
            if i+1<len(book) and book[i+1]=="so":
                so += 1
                print("so",p.stem,*book[max(0,i-5):i+9])
            if i+2<len(book) and book[i+1]=="so" and take.fullmatch(book[i+2]):
                then += 1
                print("then",p.stem,*book[max(i-7,0):i+8])
        left = {key:set() for key in terms}
        for i,w in enumerate(book):
            if not w.startswith(("bal","pal","opob","opop")):
                continue
            for key,pattern in terms.items():
                if pattern.fullmatch(w):
                    left[key].add(i)
                if joined[key].fullmatch(w):
                    totals[key]["joined"] += 1
                    print("joined",p.stem,key,*book[max(0,i-5):i+6])
        draws = [rng.sample(range(len(book)),len(positions)) for _ in range(999)] if positions and any(left.values()) else []
        for key,places in left.items():
            if not places:
                continue
            totals[key]["term"] += len(places)
            totals[key]["next"] += sum(i-1 in places for i in positions)
            totals[key]["mixed"] += sum(i-1 in places for draw in draws for i in draw)
            for i in positions:
                if any(j in places for j in range(i-4,i)):
                    totals[key]["near"] += 1
                    print("near",p.stem,key,*book[max(i-8,0):i+8])
    print(collection,"verbs",forms,"before",before.most_common(12),flush=True)
    for key,n in totals.items():
        yield [collection,len(names),key,n["term"],verbs,n["next"],n["joined"],n["near"],so,then,round(n["mixed"]/999,5)]


if __name__ == "__main__":
    data = [row for name,folder in [("CoReMA","corema"),("ReM","rem"),("ReF","ref/ReF-v1.0.2")]
            for row in count(name,folder)]
    with (cure.ROOT/"meaning/note-balden.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source files term count verbs adjacent joined near so then mixed".split())
        wr.writerows(data)
    for row in data:
        print(*row)
