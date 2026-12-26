"""Check the writer's tall-letter group with the two leading doubles left out."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib
import re
from statistics import mean

import grid

fake = importlib.import_module("star-sheet-fake")
leaders = ["qokeedy","qokeey"]
categories = ["qo dy","qo y","other dy","other y"]


def family(word):
    if word in leaders:
        return word
    if not re.search(r"[ktpf]e+(dy|y)$",word) or re.search(r"(ch|sh)e+(dy|y)$",word):
        return None
    return ("qo" if word.startswith("qo") else "other")+(" dy" if word.endswith("dy") else " y")


def stats(pages,sheets):
    words,seen,hits,expected = Counter(),Counter(),Counter(),Counter()
    for p in sorted(sheets):
        lines = [a for _,_,a in pages[p]]
        counts = Counter(w for a in lines for w in a)
        n = sum(counts.values())
        words.update(counts)
        for a in lines:
            seen.update(a[:-1])
            hits.update(x for x,y in zip(a,a[1:]) if x==y)
        for w,k in counts.items():
            expected[w] += (n-len(lines))*k*(k-1)/(n*(n-1))
    return words,seen,hits,expected


def measure(values,book):
    words,seen,hits,expected = values
    for label in leaders+categories+["Rest"]:
        groups = categories if label=="Rest" else [label]
        kinds = sorted(w for w in words.keys()|book.keys() if family(w) in groups)
        uses,places,actual,chance = [sum(c[w] for w in kinds) for c in values]
        shared = [w for w in kinds if seen[w] and book[w]]
        covered = sum(book[w] for w in shared)
        weighted = sum(book[w]*hits[w]/seen[w] for w in shared)
        yield [label,uses,places,actual,round(chance,7),round(1000*actual/places,6) if places else -1,
               sum(book[w] for w in kinds),covered,round(1000*weighted/covered,6) if covered else -1]


def rows():
    sheets,_,trial = fake.context()
    book = stats(trial(("Book",0)),sheets)[1]
    for name,space,pages,_,_ in fake.sites.sources():
        for row in measure(stats(pages,sheets),book):
            yield [name,space,0,*row]
    def run(seed):
        values = stats(trial(("Shared",seed)),sheets)
        return [["Shared","Closed",seed,*row] for row in measure(values,book)]
    with ThreadPoolExecutor(3) as pool:
        for group in pool.map(run,[684000+100*j for j in range(16)]):
            yield from group


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-tall.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source spaces seed group uses places doubles chance rate book covered weighted".split())
        wr.writerows(data)
    print(len(data))
    for i in range(7):
        group = data[42+i::7]
        print(*data[i])
        print([(r[4],r[6]) for r in data[i:42:14]],
              [round(mean(r[k] for r in group if r[k]>=0),4) for k in range(4,12)])
