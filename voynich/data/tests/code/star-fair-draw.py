"""Compare the best sheet in three books using identical draws by length."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
from statistics import mean

import grid

match = importlib.import_module("star-same-length")


def split(pages, sheets, exclude):
    bins = {p:defaultdict(Counter) for p in sheets}
    for p in sheets:
        for line, _, words in pages[p]:
            if line not in exclude:
                for word in words:
                    bins[p][min(11,len(match.variety.signs(word)))][word] += 1
    return bins


def counts(books):
    limits = {i:min(sum(page[i].values()) for book in books for page in book.values())
              for i in range(1,12)}
    total = sum(limits.values())
    if total <= 200:
        return limits
    take = {i:k*200//total for i,k in limits.items()}
    order = sorted(limits, key=lambda i:(-(limits[i]*200 % total),i))
    for i in order[:200-sum(take.values())]:
        take[i] += 1
    assert sum(take.values()) == 200 and all(take[i]<=limits[i] for i in take)
    return take


def best(book, sheets, take):
    scores = {p:sum(match.expected(book[p][i],k) for i,k in take.items()) for p in sheets}
    means = {s:mean(scores[p] for p in sheets if sheets[p]==s) for s in sorted(set(sheets.values()))}
    win = max(means,key=means.get)
    rest = mean(scores[p] for p in sheets if sheets[p]!=win)
    return [win,round(means[win],6),round(means[win]-rest,6)]


def rows():
    sheets,exclude,trial = match.fake.context()
    book = split(trial(("Book",0)),sheets,exclude)
    for page in book.values():
        for i in range(1,12):
            page.setdefault(i,Counter())
    def compare(seed):
        modes = ["Shared","Separate"]
        copies = [split(trial((mode,seed)),sheets,exclude) for mode in modes]
        take = counts([book,*copies])
        real = best(book,sheets,take)
        out = []
        for mode,copy in zip(modes,copies):
            other = best(copy,sheets,take)
            hits = [int(other[i]>=real[i]) for i in (1,2)]
            out.append([mode,seed,sum(take.values())," ".join(map(str,take.values())),
                        *real,*other,*hits,min(hits)])
        return out
    with ThreadPoolExecutor(3) as pool:
        for pair in pool.map(compare,[684000+100*j for j in range(32)]):
            yield from pair


if __name__ == "__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-fair-draw.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source seed size counts real score gap fake high lead ash asg both".split())
        wr.writerows(data)
    print(data[:2])
    for start in (0,1):
        group = data[start::2]
        print(group[0][0],Counter(r[2] for r in group),Counter(r[4] for r in group),
              Counter(r[7] for r in group),[sum(r[i] for r in group) for i in range(10,13)])
        for col in (5,6,8,9):
            vals = [r[col] for r in group]
            print(col,min(vals),mean(vals),max(vals))
