"""Compare how many pages double the same word in real and artificial star text."""
import csv
import importlib
import grid

lines = importlib.import_module("recipe-word-lines")
warm = importlib.import_module("first-warm")
made = importlib.import_module("star-made-up")


def samples(starts):
    t,real,_ = warm.long.layout()
    take = [i for i,p in enumerate(t["pages"]) if p[1].startswith("T")]
    assert len(take)==14 and take[0]>=2
    use = [take[0]-2,take[0]-1,*take]
    table = dict(t,**{k:[t[k][i] for i in use] for k in ("pages","lines")})
    names = [p[0] for p in table["pages"][2:]]
    for src,pages in lines.copies():
        assert set(pages)-set(names)=={"f115r"} and set(names)<=set(pages)
        yield src,0,{p:pages[p] for p in names}
    keys = {(p,l,j):"" for p,layout in zip(names,table["lines"][2:],strict=True)
            for n,_,_,_,l in layout for j in range(n)}
    for seed in starts:
        fake = warm.generate(table,seed,"Base",keys,made.code)
        pages = {p:[[fake[p,l,j] for j in range(n)] for n,_,_,_,l in layout]
                 for p,layout in zip(names,table["lines"][2:],strict=True)}
        yield "Fake",seed,pages


def rows():
    for src,seed,pages in samples(range(845000,848200,100)):
        for part,length in (("Whole",10000),("First",160),("Last",160)):
            sub = list(lines.test(pages,length,"First" if part=="First" else "Last",199))
            best = max(sub,key=lambda r:r[1])
            yield [src,seed,part,best[0],best[1],best[3],best[4],best[5],sum(r[1]==best[1] for r in sub)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/recipe-word-writer.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source run part word pages expected same any ties".split())
        wr.writerows(data)
    for part in ("Whole","First","Last"):
        group = [r for r in data if r[2]==part and r[1]]
        print(part,sorted(r[4] for r in group))
        for r in data:
            if r[2]==part and not r[1]:
                print(*r,sum(q[4]>=r[4] for q in group),sum(q[7]<=r[7] for q in group))
