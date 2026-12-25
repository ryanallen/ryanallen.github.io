"""Which labels occur in a paragraph on their own page?

    python tools/labels-near.py sources/corpora
"""
from collections import Counter, defaultdict
import csv
from math import factorial
import random
import grid

NAMES = {"A":"Stars", "B":"Baths", "P":"Small plants"}


def sample(split=False):
    groups = defaultdict(list)
    words, labels, tags = defaultdict(list), defaultdict(set), {}
    for line in grid.read_voynich():
        if line["sequence"]:
            continue
        p = line["page"]
        tags[p] = line["section"], line["hand"], line["currier"]
        w = grid.words_of(line["body"], split)
        if line["unit"] == "P":
            words[p].extend(x for x in w if x.isalpha())
        elif line["unit"] == "L" and len(w)==1 and w[0].isalpha() and len(w[0])>=4:
            labels[p].add(w[0])
    for p in sorted(labels):
        section,hand,style = tags[p]
        if hand and section and len(words[p])>20:
            groups[tags[p]].append(p)
    return {k:v for k,v in sorted(groups.items()) if len(v)>1}, words, labels


def exact(matrix):
    # Each way to deal the first i piles has used a subset of i pages.
    dist = {0:Counter({0:1})}
    for row in matrix:
        new = defaultdict(Counter)
        for mask,counts in dist.items():
            for j,hits in enumerate(row):
                if not mask & (1<<j):
                    out = new[mask | (1<<j)]
                    for score,n in counts.items():
                        out[score+hits] += n
        dist = new
    hist = dist[(1<<len(matrix))-1]
    assert sum(hist.values()) == factorial(len(matrix))
    return hist


def combine(a,b):
    hist = Counter()
    for x,n in a.items():
        for y,m in b.items():
            hist[x+y] += n*m
    return hist


def score(groups,text,labels):
    full = Counter({0:1})
    own = other = count = size = 0
    for (section,hand,style),pages in groups.items():
        n = len(pages)
        hits = [[len(labels[a] & set(text[b])) for b in pages] for a in pages]
        yes = sum(hits[i][i] for i in range(n))
        elsewhere = (sum(map(sum,hits))-yes)/(n-1)
        dist = exact(hits)
        m = sum(len(labels[p]) for p in pages)
        yield NAMES[section]+" hand "+hand,n,m,yes,elsewhere,dist
        full = combine(full,dist)
        own += yes
        other += elsewhere
        count += m
        size += n
    yield "All",size,count,own,other,full


def pretend(groups,text,labels,number,rng):
    # Ruin the sentences, then copy a few random words onto picture tags.
    body, tags = {}, {}
    for pages in groups.values():
        for p,q in zip(pages,rng.sample(pages,len(pages))):
            body[p] = rng.sample(text[p],len(text[p]))
            tags[p] = set(labels[q])
            if number:
                choices = sorted({w for w in body[p] if len(w)>=4} - tags[p])
                if not choices:
                    raise ValueError(p)
                tags[p].remove(rng.choice(sorted(tags[p])))
                tags[p].add(rng.choice(choices))
            assert len(tags[p])==len(labels[q])
    return body,tags


def main():
    rng = random.Random(173)
    rows = []
    for split in (False,True):
        groups,text,labels = sample(split)
        for kind,body,tags in [("Manuscript",text,labels),
                               ("Scrambled",*pretend(groups,text,labels,0,rng)),
                               ("One copied per page",*pretend(groups,text,labels,1,rng))]:
            for name,n,m,own,other,hist in score(groups,body,tags):
                tail = sum(v for k,v in hist.items() if k>=own)/sum(hist.values())
                rows.append(["Split" if split else "Join",kind,name,n,m,own,f"{other:.3f}",f"{100*tail:.8f}"])
    with (grid.ROOT/"meaning/labels-near.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("spaces book group pages labels here other percent".split())
        w.writerows(rows)
    print(*rows,sep="\n")


if __name__=="__main__":
    main()
