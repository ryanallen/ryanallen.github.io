"""Look for the words of one page on equally long pieces of other pages."""
from itertools import islice
import csv
import importlib
from statistics import mean
import grid

bath = importlib.import_module("plant-star-baths")


def comparisons(pages,groups):
    stars = [p for s,ps in groups.items() if s.startswith("T") for p in ps]
    baths = [p for s,ps in groups.items() if s.startswith("M") for p in ps]
    assert len(set(stars+baths))==24
    def first(p,n):
        words = [w for line in bath.inside.books.take(pages[p],n) for w in line]
        assert len(words)==n
        return words
    refs = {p:{w for w in first(p,190) if w.isalpha()} for p in stars+baths}
    match = {}
    for p in stars:
        ws = first(p,320)
        for q,words in refs.items():
            if p!=q:
                match[p,q] = sum(w in words for w in ws)
    return stars,baths,match


def measure(comp,trio):
    stars,baths,match = comp
    out = [p for p in stars if p not in trio]
    assert len(out)==9
    def rate(ref):
        return 100*mean(match[p,q] for p in trio for q in ref if p!=q)/320
    a,b,c = [rate(ref) for ref in (trio,out,baths)]
    return [round(v,5) for v in (a,b,c,a-b,a-c)]


def rows():
    for src,_,pages,groups in islice(bath.samples(),3):
        comp = comparisons(pages,groups)
        for s,trio in groups.items():
            if s.startswith("T"):
                yield [src,s,",".join(trio),*measure(comp,trio)]


def save(name,header,data):
    with (grid.ROOT/("meaning/"+name+".tsv")).open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow(header.split())
        wr.writerows(data)


if __name__=="__main__":
    data = list(rows())
    save("plant-star-home","source sheet pages home away baths extra over",data)
    for row in data:
        print(*row)
