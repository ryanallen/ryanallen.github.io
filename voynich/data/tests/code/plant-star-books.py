"""Score pairs on equal lengths with and without the original line breaks."""
import importlib
import random
import csv
import numpy as np
import grid

fake = importlib.import_module("plant-star-fake-lines")
german = importlib.import_module("recipe-word-german")


def take(lines,n=4800):
    out = []
    for ws in lines:
        if n<=0:
            break
        if ws:
            out.append(ws[:n])
            n -= len(out[-1])
    assert n==0
    return out


def rem():
    for path in sorted((grid.ROOT/"sources/corpora/rem").glob("*.xml")):
        label,cols = german.stack.german(path,True)
        lines = [ws for c in cols for ws in c if ws]
        if not label or sum(map(len,lines))<9600:
            continue
        last = take([ws[::-1] for ws in reversed(lines)])
        kind = "Prose" if label.startswith("German prose") else "Verse"
        yield kind,path.stem,[take(lines),[ws[::-1] for ws in reversed(last)]]


def samples():
    yield from rem()
    for src,groups in fake.made.cross.readings():
        yield "Book",src,[take(lines) for lines in groups]
    for seed,groups in fake.made.samples(range(861000,862200,100)):
        real = [take(lines) for lines in groups]
        yield "Fake",str(seed),real
        rng = random.Random(seed)
        yield "Random",str(seed),[[rng.sample(ws,len(ws)) for ws in lines] for lines in real]


def measure(groups):
    for cut in ("Lines","Eight"):
        if cut=="Eight":
            flat = [[w for ws in lines for w in ws] for lines in groups]
            groups = [[allwords[k:k+8] for k in range(0,4800,8)] for allwords in flat]
        a,b = fake.pools(groups)
        source = fake.agree.sample(a,None)
        target = fake.agree.sample(b,None)
        result = fake.evaluate(source,b,199,np.random.default_rng(858))
        yield [cut,len(source),len(source.keys()&target.keys()),*result]


if __name__=="__main__":
    data = [[kind,src,*r] for kind,src,groups in samples() for r in measure(groups)]
    with (grid.ROOT/"meaning/plant-star-books.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("kind source cut pairs shared lines hits expected extra high".split())
        wr.writerows(data)
    for r in data:
        if r[0]=="Book":
            print(*r)
    for kind in ("Prose","Verse","Fake","Random"):
        for cut in ("Lines","Eight"):
            sub = [r for r in data if r[0]==kind and r[2]==cut]
            print(kind,cut,len(sub),sum(r[-1]<=9 for r in sub),sorted(r[-2] for r in sub))
