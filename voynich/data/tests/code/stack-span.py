"""Physical start positions when measured lines have similar widths.

    python tools/stack-span.py sources/corpora
"""
from collections import defaultdict
import csv
import importlib
import random

width = importlib.import_module("stack-width")
ruler = importlib.import_module("stack-ruler")
grid = width.grid


def original(named=False):
    pages = defaultdict(list)
    for r in grid.read_voynich():
        if r["unit"]=="P" and not r["sequence"] and r["currier"] in ("A","B"):
            pages[r["page"]].append(r)
    boxes = width.b.boxes(pages)
    for p,lines in pages.items():
        locs,unit = width.starts(lines,boxes[p])
        if not unit:
            continue
        runs = defaultdict(list)
        for run,i,k,x,y,_ in locs:
            runs[i].append((run,not k,x/unit,y))
        page = []
        for i,line in enumerate(lines):
            key = line["locus"]
            words = grid.words_of(line["body"],False)
            a = boxes[p].get((key,1))
            b = boxes[p].get((key,len(words)))
            if (len(words)<3 or not a or not b or a[0]!=words[0] or b[0]!=words[-1]
                    or a[2]>=b[1] or abs(a[3]-b[3])>5*unit):
                page.append(None)
                continue
            group = [r for r in runs[i] if a[1]/unit<=r[2]<b[1]/unit and abs(r[3]-a[3])<=5*unit]
            page.append(((b[2]-a[1])/unit,group))
        label="Voynich "+lines[0]["currier"]
        if named:
            yield label,page,[r["locus"] for r in lines]
        else:
            yield label,page


def invented():
    rng = random.Random(167)
    for name,pages in ruler.books():
        label = "German" if name.startswith("German ") else name
        for rows in pages:
            page = []
            for i,words in enumerate(rows):
                if len(words)<3:
                    page.append(None)
                    continue
                runs = [(w,first,x,i) for w,first,x in ruler.places(words,rng)]
                # The simulated last edge sits at a length determined by the row.
                if runs:
                    right = sum(map(len,words))+.6*(len(words)-1)
                    page.append((right-runs[0][2],runs))
                else:
                    page.append(None)
            yield label,page


def count(rows,out):
    for i,b in enumerate(rows):
        if b is None:
            continue
        for j in range(max(0,i-5),i):
            a = rows[j]
            if a is None or abs(a[0]-b[0])>3:
                continue
            distance = "Adjacent" if i-j==1 else "Two to five"
            for cut in (1,3):
                if abs(a[0]-b[0])<=cut:
                    out[cut,distance][0] += 1
            for w,start,x,y in a[1]:
                for v,first,u,z in b[1]:
                    if start!=first or y>=z or w!=v:
                        continue
                    for cut in (1,3):
                        if abs(a[0]-b[0])<=cut:
                            data = out[cut,distance]
                            col = 1+2*int(first)
                            data[col] += 1
                            data[col+1] += abs(x-u)<=1


def main():
    result = defaultdict(lambda:defaultdict(lambda:[0]*5))
    for reader in (original,invented):
        for name,rows in reader():
            count(rows,result[name])
    data = [[name,*key,*v] for name,d in result.items() for key,v in sorted(d.items())]
    print(*data,sep="\n")
    with (grid.ROOT/"meaning/stack-span.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("book limit rows pairs inner aligned start left".split())
        w.writerows(data)


if __name__=="__main__":
    main()
