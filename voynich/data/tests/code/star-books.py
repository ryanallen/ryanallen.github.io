"""Give readable books the star page sizes in page order and in sheet order."""
import csv
import importlib
import random
from statistics import mean

import grid

trades = importlib.import_module("star-trades")


def rows():
    sheets,_,trial = trades.even.draw.match.fake.context()
    original = trial(("Book",0))
    pages = {p:[w for _,_,a in original[p] for w in a] for p in sorted(sheets)}
    size = sum(map(len,pages.values()))
    yield ["Voynich","Pages",0,size,*trades.score(pages,sheets)]
    for name,reader,path in [("Ricette",grid.read_ricette,grid.CONTROLS/"ricette-raw.txt"),
                             ("Macer",grid.read_macer,grid.MACER)]:
        lines = reader(path.read_text(encoding="utf8",errors="replace"))
        words = [w for line in lines for w in grid.words_of(line["body"],True) if w.isalpha()]
        print(name,len(words),size,words[:5],words[-5:])
        assert len(words)>=size+19
        for j in range(20):
            start = round((len(words)-size)*j/19)
            for mode in ["Pages","Sheets","Mixed"]:
                section = words[start:start+size]
                if mode=="Mixed":
                    random.Random(696000+j).shuffle(section)
                order = sorted(pages,key=lambda p:(sheets[p],p)) if mode=="Sheets" else sorted(pages)
                block = {}
                at = 0
                for p in order:
                    end = at+len(pages[p])
                    block[p] = section[at:end]
                    at = end
                assert at==size and all(len(block[p])==len(pages[p]) for p in pages)
                yield [name,mode,start,size,*trades.score(block,sheets)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-books.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("book order start size winner t2 high lead average".split())
        wr.writerows(data)
    print(data[0])
    for name in ["Ricette","Macer"]:
        parts = [r for r in data if r[0]==name]
        for j in range(3):
            group = parts[j::3]
            print(name,group[0][1],[round(mean(r[i] for r in group),4) for i in (6,7,8)],
                  [sum(r[i]>=data[0][i] for r in group) for i in (6,7,8)],
                  sum(r[6]>=data[0][6] and r[7]>=data[0][7] for r in group))
        print("More on sheets",sum(a[8]>b[8] for a,b in zip(parts[1::3],parts[::3])))
