"""Would the first word on a line have fitted at the end of the line before?

    python tools/room-next.py sources/corpora

Use the typical length of the other lines in the same column to estimate
the space available. Compare with other first words in the same column.
"""
import csv
import importlib
import statistics as st
import numpy as np

margin = importlib.import_module("room-margin")
stack = margin.pairs.room.stack
grid = stack.grid


def score(name,change,book,pages):
    used = total = missed = 0
    expected = 0.
    pairs = []
    for page in pages:
        if len(page)<5 or not all(page):
            continue
        lengths = [sum(line)+len(line)-1 for line in page]
        openings = [line[0] for line in page[1:]]
        # Include the typical next-word space and estimate the outside rail
        # with a long line, leaving the two lines being tested out.
        used += 1
        gaps = []
        for i,word in enumerate(openings):
            others = sorted(lengths[:i]+lengths[i+2:])
            width = others[int(.9*(len(others)-1))]
            gap = width-lengths[i]-1
            gaps.append(gap)
            total += 1
            missed += int(word>gap)
            expected += (sum(v>gap for v in openings)-int(word>gap))/(len(openings)-1)
        pairs.extend(zip(np.array(gaps)-st.mean(gaps),np.array(openings)-st.mean(openings)))
    r = np.corrcoef(np.array(pairs).T)[0,1]
    return [name,change,book,used,total,f"{100*missed/total:.3f}",f"{100*expected/total:.3f}",
            f"{100*(missed-expected)/total:.3f}",f"{r:.4f}"]


def main():
    data = []
    for change in (0,5,10):
        held = []
        for seed in range(19900,19908):
            for name,pages in zip(("New line","Mixed words","Cut the last word"),margin.examples(seed,change)):
                raw = [[line for _,line in page] for page in pages]
                if name=="New line" and not change:
                    assert all(sum(a)+len(a)+b[0]>45 for p in raw for a,b in zip(p,p[1:]))
                held.append(score(name,change,seed,raw))
        for method in dict.fromkeys(r[0] for r in held):
            print(change,method,np.mean([list(map(float,r[5:])) for r in held if r[0]==method],axis=0))
        data.extend(held)
    german = []
    for path in sorted((grid.ROOT/"sources/corpora/rem").glob("*.xml")):
        name,pages = stack.german(path,True)
        if len(pages)>=10:
            raw = [[list(map(len,line)) for line in page] for page in pages]
            german.append(score("German","Unknown",name,raw))
    print("German",len(german),np.median([list(map(float,r[5:])) for r in german],axis=0),
          sum(float(r[7])>0 for r in german))
    with (grid.ROOT/"meaning/room-next.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("method change book pages pairs actual other extra link".split())
        writer.writerows(data+german)


if __name__=="__main__":
    main()
