"""How often does rounding simulated word positions create a tie?

    python tools/stack-ruler.py sources/corpora
"""
import csv
import importlib
from itertools import combinations
from collections import defaultdict
import random

stack = importlib.import_module("stack-check")


def books():
    for path in sorted((stack.grid.ROOT/"sources/corpora/rem").glob("*.xml")):
        name,pages = stack.german(path,True)
        if len(pages)>=10:
            original = stack.german(path)[1]
            assert [["".join(line) for line in page] for page in pages]==original
            yield name,pages
    for name,pages in stack.controls():
        if not name.startswith("German "):
            yield name,[[[line[i:i+5] for i in range(0,len(line),5)] for line in page] for page in pages]


def places(row,rng):
    # One typical letter wide. Only the simulated positions vary.
    widths = [sum((.6 if c in "ilfa" else 1.4 if c in "mwdb" else 1)*rng.uniform(.9,1.1)
                  for c in word) for word in row]
    if len(row)<2:
        return
    left = rng.random()
    scale = (sum(map(len,row))+.6*(len(row)-1)-left)/(sum(widths)+.6*(len(row)-1))
    for i in range(len(row)-1):
        run = "".join(row[i:-1])[:6]
        if len(run)==6:
            yield run,i==0,left
        left += scale*(widths[i]+.6)


def measure(first,second):
    exact = abs(first-second)
    rounded = abs(round(first*3)-round(second*3))
    return [1,int(exact==0),int(rounded==0),int(exact<=.5),int(rounded<=1),
            int(exact<=1),int(rounded<=3)]


def main():
    assert measure(.15,.16)==[1,0,1,1,1,1,1]
    assert measure(0,.5001)==[1,0,0,0,0,1,1]
    data = []
    for name,pages in books():
        rng = random.Random(187)
        sums = [[0]*7 for _ in range(2)]
        for page in pages:
            same = defaultdict(list)
            for j,row in enumerate(page):
                for run,first,left in places(row,rng):
                    same[run,first].append((j,left))
            for (_,first),spots in same.items():
                for (i,a),(j,b) in combinations(spots,2):
                    if j==i+1:
                        sums[first] = [x+y for x,y in zip(sums[first],measure(a,b))]
        for kind,row in zip(("Inside","Start"),sums):
            data.append([name,kind,*row])
    for kind in ("Inside","Start"):
        print("German",kind,[sum(r[i] for r in data if r[0].startswith("German ") and r[1]==kind)
                             for i in range(2,9)])
    print(*data[-6:],sep="\n")
    with (stack.grid.ROOT/"meaning/stack-ruler.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("book kind pairs exact tied half half_round one one_round".split())
        writer.writerows(data)


if __name__=="__main__":
    main()
