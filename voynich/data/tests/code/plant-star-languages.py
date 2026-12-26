"""Compare equally sized eight-word lines across readable and made-up texts."""
import sys
import unicodedata
import csv
import importlib
import numpy as np
import grid

inside = importlib.import_module("plant-star-inside")
languages = importlib.import_module("recipe-word-languages")
fake = inside.fake


class WrittenWord(str):
    """Allow each letter to keep its combining marks in the pair filter."""
    def isalpha(self):
        return bool(self) and all(unicodedata.category(c)[0] in "LM" for c in self)


def cut(words):
    assert len(words)==2400
    return [words[i:i+8] for i in range(0,len(words),8)]


def samples(folder):
    for kind,src,words in languages.samples(folder):
        if len(words)>=7200:
            if kind=="Bible":
                words = [WrittenWord(w) for w in words[:7200]]
            yield kind,src,0,[cut(words[:2400]),cut(words[4800:7200])]
    for kind,src,num,_,_,parts in inside.samples():
        yield kind,src,num,[cut([w for ws in lines for w in ws]) for lines in parts]


def rows(folder):
    for name,src,num,parts in samples(folder):
        groups = fake.pools(parts)
        assert all(groups)
        for i,side in enumerate(("First","Last")):
            a,b = groups[i],groups[1-i]
            pairs = fake.agree.sample(a,None)
            shared = len(pairs.keys() & fake.agree.sample(b,None).keys())
            yield [name,src,num,side,len(pairs),shared,*fake.evaluate(pairs,b,199,np.random.default_rng(861+i))]


if __name__=="__main__":
    data = list(rows(sys.argv[1]))
    with (grid.ROOT/"meaning/plant-star-languages.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("section source run side pairs shared lines hits expected extra high".split())
        wr.writerows(data)
    for k in ("UD","Bible","Plants","Baths","Stars","Prose","Verse","Fake"):
        sub = [r for r in data if (r[0]==k and not r[2]) or (k=="Fake" and r[2])]
        print(k,len(sub),sum(r[-1]<=9 for r in sub),min(r[-2] for r in sub),max(r[-2] for r in sub))
        for r in sorted(sub,key=lambda r:r[-2])[:(6 if k in ("Plants","Baths","Stars") else 2)]:
            print(*r)
