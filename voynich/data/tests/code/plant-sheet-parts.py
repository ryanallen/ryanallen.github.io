"""Split the repeat rate by spelling after accounting for word length."""
from collections import Counter,defaultdict
import csv
import importlib
from statistics import mean
import grid

pairs = importlib.import_module("plant-sheet-pairs")


def rows():
    ref = {(r["source"],int(r["trial"])):r for r in grid.read_tsv(grid.ROOT/"meaning/plant-sheet-length.tsv")
           if r["size"]=="Joined" and r["where"]=="Same" and r["omit"]!="-"}
    for src,seed,pages,names in pairs.prior.inputs():
        all_words = Counter(w for ws in pages.values() for w in ws)
        top = min(all_words,key=lambda w:(-all_words[w],w))
        del all_words[top]
        sizes = {w:len(grid.currier_signs(w)) for w in all_words}
        totals = Counter()
        for w,m in all_words.items():
            totals[sizes[w]] += m
        sheets = defaultdict(list)
        counts,lengths,den = {},{},{}
        for p,ws in pages.items():
            sheets[names[p]].append(p)
            c = counts[p] = Counter(w for w in ws if w!=top)
            lengths[p] = Counter(sizes[w] for w in ws if w!=top)
            n = sum(c.values())
            den[p] = n*(n-1)
        def gap(table,key):
            def value(p):
                k = table[p][key]
                return 10000*k*(k-1)/den[p]
            v = [mean(value(p) for p in group) for group in sheets.values()]
            return mean(v[:5])-mean(v[-5:])
        freq = {k:gap(lengths,k) for k in totals}
        items = []
        for w,m in all_words.items():
            if m<2:
                continue
            k = sizes[w]
            z = totals[k]
            length = freq[k]*m*(m-1)/(z*(z-1))
            raw = gap(counts,w)
            items.append((w,k,m,raw,length,raw-length))
        items.sort(key=lambda r:(-r[-1],r[0]))
        total = sum(r[-1] for r in items)
        assert abs(total+float(ref[src,seed]["gap"]))<1e-6
        five = sum(r[-1] for r in items[:5])
        for i,(w,k,m,a,b,d) in enumerate(items,1):
            if seed and i>5:
                break
            yield [src,seed,top,i,w,k,m,*[round(x,7) for x in (a,b,d,total,five,total-five)]]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-sheet-parts.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("source trial omit rank word size uses raw length extra total five rest".split())
        wr.writerows(data)
    for src in ("ZL","IT","RF"):
        a = [r for r in data if r[0]==src]
        print(src,len(a),*a[0][-3:],[(r[4],r[9]) for r in a[:5]+a[-3:]])
    fake = [r for r in data if r[1] and r[3]==1]
    print(len(data),len(fake),sum(r[-2]>=data[0][-2] for r in fake),mean(r[-2] for r in fake))
