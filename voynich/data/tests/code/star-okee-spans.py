"""Compare guesses on the same spans in three readings."""
from collections import Counter,defaultdict
import csv
import importlib
from random import Random
import re
from statistics import mean

import grid

readers = importlib.import_module("star-okee-readers")
prior = readers.prior
align = importlib.import_module("star-okee-places")


def places():
    names,copies = align.prior.sample()
    for l,s in sorted(names.items()):
        a,b,d = [copies[k].get(l,[]) for k in ("ZL","IT","RF")]
        (x,m),(y,n),(z,o) = map(align.slots,(a,b,d))
        other = [{key:line[i] for i,key in by.items()} for line,by in [(b,n),(d,o)]]
        for i in range(1,len(a)-1):
            if not all(w.isalpha() for w in a[i-1:i+2]) or not prior.eligible(a[i]):
                continue
            event, = prior.places({"p":[a[i-1:i+2]]},{"p":s})
            if not readers.filtered([event],"Apart"):
                continue
            matches = {"ZL":event}
            if len(x)==len(y)==len(z):
                for label,table in zip(("IT","RF"),other,strict=True):
                    mid,nxt = (table.get(m[j],"") for j in (i,i+1))
                    if mid.isalpha() and prior.eligible(mid) and re.fullmatch(r"(?:[a-z]|@[0-9]{3})+",nxt):
                        e, = prior.places({"p":[[a[i-1],mid,nxt]]},{"p":s})
                        matches[label] = (*e[:4],re.match(r"@[0-9]{3}|.",nxt)[0],*e[5:])
            yield matches


def score(events):
    return prior.gain(events,[e[2] for e in events],6)


def rows():
    rng = Random(766)
    allplaces = list(places())
    full = [m["ZL"] for m in allplaces]
    assert len(full)==727 and score(full)==.014512999
    orig = defaultdict(list)
    for e in full:
        orig[e[0]].append(e)
    for mode in ("Plain","Numbered"):
        keep = [m for m in allplaces if len(m)==3 and (mode=="Numbered" or all(e[6].isalpha() for e in m.values()))]
        ref = [m["ZL"] for m in keep]
        sizes = Counter(e[0] for e in ref)
        assert len(sizes)==8
        draws = [score([e for s,n in sizes.items() for e in rng.sample(orig[s],n)]) for _ in range(999)]
        for key in ("ZL","IT","RF"):
            events = [m[key] for m in keep]
            y = [e[2] for e in events]
            gain = score(events)
            first = prior.gain(events,y,4)
            diff = sum(a[6]!=b[6] for a,b in zip(ref,events,strict=True))
            middle = sum(a[1:3]!=b[1:3] for a,b in zip(ref,events,strict=True))
            repeat = len(events)-len(readers.filtered(events,"Apart"))
            varied,hit = readers.mixes(events,rng,999)
            yield [mode,key,len(events),sum(y),diff,middle,repeat,first,gain,
                   sum(x>0 for x in readers.sheet_scores(events,y,6)),varied,hit,
                   round(mean(draws),9),sum(x<=gain for x in draws)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/star-okee-spans.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("mode copy words longer changed middle repeats first whole better varied hit average below".split())
        wr.writerows(data)
    for row in data:
        print(*row)
