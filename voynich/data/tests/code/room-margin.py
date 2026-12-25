"""Could a fixed margin shorten words at both ends of crowded lines?

    python tools/room-margin.py sources/corpora
"""
import csv
import importlib
import random

pairs = importlib.import_module("room-pairs")
grid = pairs.grid


def examples(seed,change):
    rng = random.Random(seed)
    def word():
        return 1+sum(rng.randrange(2) for _ in range(7))
    fixed,mixed,last = [],[],[]
    for _ in range(80):
        lines = []
        widths = [45+rng.randint(-change,change) for j in range(14)]
        pending = word()
        for width in widths:
            here = []
            used = 0
            while used+pending<=width:
                here.append(pending)
                used += pending+1
                pending = word()
            assert sum(here)+len(here)-1<=width<sum(here)+len(here)+pending
            lines.append((False,here))
        fixed.append(lines)
        bag = [n for _,line in lines for n in line]
        rng.shuffle(bag)
        random_lines,trimmed = [],[]
        for cap,(_,line) in zip(widths,lines):
            vs = [bag.pop() for _ in line]
            random_lines.append((False,vs))
            # Shorten only the last word. A line can still run over.
            space = cap-sum(vs[:-1])-len(vs)+1
            trimmed.append((False,vs[:-1]+[max(1,min(vs[-1],space))]))
        assert not bag
        mixed.append(random_lines)
        last.append(trimmed)
    return fixed,mixed,last


def main():
    data = []
    for change in (0,5,10):
        for seed in range(19900,19908):
            books = examples(seed,change)
            for name,pages in zip(("Start another line","Mix the words","Trim only the last word"),books):
                over = sum(sum(v)+len(v)-1>45 for page in pages for _,v in page)
                for extra in (1,2):
                    stats = pairs.summarize("",name,pages,extra)
                    data.append([change,seed,*stats[1:],over])
    for change in (0,5,10):
        for name in dict.fromkeys(row[2] for row in data):
            part = [r for r in data if r[0]==change and r[2]==name and r[3]==1]
            print(change,name,[round(sum(float(r[i]) for r in part)/len(part),4) for i in (7,8,9,10,11)])
    with (grid.ROOT/"meaning/room-margin.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("change seed method extra pages pairs shorter mean first middle last total over".split())
        writer.writerows(data)


if __name__=="__main__":
    main()
