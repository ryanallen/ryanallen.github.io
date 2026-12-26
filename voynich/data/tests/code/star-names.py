"""Locate shared spellings in six readings, moving lines together in the control."""
from collections import Counter,defaultdict
import csv
import importlib
import random

import grid

fake = importlib.import_module("star-sheet-fake")


def rows():
    sheets,_ = fake.aside.setup()
    target = sorted(p for p in sheets if sheets[p]=="T2")
    assert target==["f104r","f104v","f115v"]
    lines = {}
    seen = defaultdict(lambda:defaultdict(set))
    for index,(key,space,pages,_,_) in enumerate(fake.sites.sources()):
        if index==0:
            assert (key,space)==("ZL","Closed")
        for page in sorted(sheets):
            for line,_,words in pages[page]:
                assert lines.setdefault(line,page)==page
                for w in set(words):
                    seen[w][line].add(index)
    assert index==5
    def check(mapping):
        selected = []
        for w,places in seen.items():
            first = {mapping[line] for line,keys in places.items() if 0 in keys}
            if len(first)<2 or not first<=set(target):
                continue
            both = target[-1] in first
            other = {mapping[line] for line in places}-set(target)
            agree = [line for line,keys in places.items() if len(keys)==6 and mapping[line] in target]
            stable = {mapping[line] for line in agree}
            good = len(stable)>=2 and (not both or target[-1] in stable) and not other
            selected.append([w,int(both),int(good),sorted(line for line,keys in places.items() if 0 in keys),
                             sorted(agree),sorted(other)])
        return sorted(selected)
    result = check(lines)
    assert len(result)==16 and sum(row[1] for row in result)==10
    def counts(items):
        return [sum(row[1] for row in items),sum(row[1]*row[2] for row in items),
                len(items),sum(row[2] for row in items)]
    actual = counts(result)
    print(len(lines),actual)
    for w,both,good,first,agree,other in result:
        print(w,both,good,first,agree,other)
        yield ["Book",0,w,both,good,*[" ".join(v) or "-" for v in (first,agree,other)],*actual]
    names = sorted(lines)
    labels = [lines[l] for l in names]
    hits = Counter()
    for seed in range(687000,687499):
        mixed = labels[:]
        random.Random(seed).shuffle(mixed)
        tally = counts(check(dict(zip(names,mixed))))
        hits.update(i for i,(a,b) in enumerate(zip(tally,actual)) if a>=b)
        yield ["Mixed",seed,"-",0,0,"-","-","-",*tally]
    print([hits[i] for i in range(4)])


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-names.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("kind seed word both good first agree other halves firm total kept".split())
        wr.writerows(data)
