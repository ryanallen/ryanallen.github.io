"""Rank the best two intact sheets against every trio in the same book."""
import importlib
m = importlib.import_module("plant-star-mood")
test = importlib.import_module("plant-star-baseline")


def rows():
    for label,js in (("Usual",m.original),("More",m.larger)):
        try:
            m.bath.made.script = js
            for src,num,pages,groups in m.samples(range(920000,922400,100)):
                if not num and label!="Usual":
                    continue
                chosen = sorted((r for r in test.ranks(pages,groups) if r[0]!="Mixed"),key=lambda r:-r[5])
                a,b = chosen[:2]
                yield [src,num,label if num else "Book",a[0],a[5],a[-1],b[0],b[5],b[-1]]
        finally:
            m.bath.made.script = m.original


if __name__=="__main__":
    data = list(rows())
    test.home.save("plant-star-two","source run setting first high rank next score second",data)
    for ref in data[:3]:
        print(*ref)
        for label in ("Usual","More"):
            sub = [r for r in data if r[2]==label]
            assert len(sub)==24
            ranks = [r[5]<=ref[5] and r[8]<=ref[8] for r in sub]
            sizes = [r[4]>=ref[4] and r[7]>=ref[7] for r in sub]
            print(label,sum(ranks),sum(sizes),sum(a and b for a,b in zip(ranks,sizes)))
