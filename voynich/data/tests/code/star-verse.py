"""Check the readable books after cutting the printers’ and editors’ notes."""
import csv
import importlib
import random
import re
from statistics import mean

import grid

trades = importlib.import_module("star-trades")


def recipes(text):
    a = text.splitlines()
    assert len(a)==210 and a[203].strip()=="Finito di stampare"
    body = "\n".join(a[:202]).replace("Nel ms. questa è la prima.","")
    return grid.read_ricette(body.replace("[1]","").replace("]",""))


def verse(text):
    a = text.splitlines()
    heads = [2159]+[i for i in range(2160,7480) if len(a[i].strip())<40 and re.search("macer|florid",a[i],re.I)]
    assert len(heads)==94
    picked = []
    for j,end in zip(heads,heads[1:]+[7480]):
        # Two long hexameters extend as far as the notes do.
        stop = next((i for i in range(j+15,end) if len(a[i].strip())>55 and i not in (5800,6713)),end)
        if stop<end:
            assert re.match(r"^\W*\d+",a[stop])
        picked.extend(i for i in range(j+1,stop) if not a[i].isupper() and
                      len(a[i].strip())>=20 and re.search(r"[A-Za-z]{3}",a[i]))
    anchors = [(k,int(a[i].split()[0])) for k,i in enumerate(picked,1) if a[i].split()[0].isdigit()]
    assert len(picked)==2229 and len(anchors)==436 and sum(k==n for k,n in anchors)==434
    print("Disagreements",[(k,n) for k,n in anchors if k!=n])
    return [grid.control_line(a[i],f"macer.{i}") for i in picked]


def rows():
    sheets,_,trial = trades.even.draw.match.fake.context()
    original = trial(("Book",0))
    pages = {p:[w for _,_,a in original[p] for w in a] for p in sorted(sheets)}
    size = sum(map(len,pages.values()))
    yield ["Voynich","Pages",0,size,*trades.score(pages,sheets)]
    for name,reader,path in [("Ricette",recipes,grid.CONTROLS/"ricette-raw.txt"),
                             ("Macer",verse,grid.MACER)]:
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
    with (grid.ROOT/"meaning/star-verse.tsv").open("w",encoding="utf8",newline="") as f:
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
