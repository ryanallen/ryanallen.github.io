"""How sensitive are the label scores to the lower left block on f75v?

    python tools/labels-pool.py sources/corpora

For the block comparison see VViews, Voynich Ninja, thread 2769.
"""
import csv
import grid
import importlib

eight=importlib.import_module("labels-eight")
deal=eight.deal
readers=deal.readers
key="f75v"


def examine():
    data=[]
    for rows in [grid.read_voynich(),readers.read("IT2a-n.txt",{key}),readers.read("RF1b-e.txt",{key})]:
        lines={int(r["locus"].split(".")[1]):(r["unit"],r["body"]) for r in rows if r["page"]==key and not r["sequence"]}
        assert lines[49][0]==lines[57][0]=="P"
        group=[lines[i] for i in range(50,57)]
        assert all(t=="L" for t,w in group)
        data.append(group)
    assert data[0]==data[1]==data[2]
    print(data[0])
    return {int(r["locus"].split(".")[1]):grid.words_of(r["body"],False)
            for r in grid.read_voynich() if r["page"]==key and r["unit"]=="L" and not r["sequence"]}


def main():
    lines=examine()
    parts=list(deal.rank.sets())[:-1]
    checked=deal.reliable(set().union(*(labels.keys() for _,_,labels in parts)))
    base=[(name,sorted(labels),eight.build(body,labels,checked)) for name,body,labels in parts if key not in labels]
    (name,body,labels),=[r for r in parts if key in r[2]]
    ways=[("As typed",[]),("Leave out olol",[52]),("Leave out the block",range(50,57)),
          ("Put in paragraph",range(50,57))]
    ways+=[("Seven labels",range(i,i+7)) for i in sorted(lines) if all(j in lines for j in range(i,i+7))]
    output=[]
    for version,skip in ways:
        new={v[0] for i,v in lines.items() if i not in skip and len(v)==1 and v[0].isalpha() and len(v[0])>=4}
        if not skip:
            assert new==labels[key]
        tags={**labels,key:new}
        text=body.copy()
        names,paragraphs=checked
        if version=="Put in paragraph":
            moved=[w for i in skip for w in lines[i] if w.isalpha()]
            text[key]=body[key]+moved
            paragraphs={**paragraphs,key:paragraphs[key]|set(moved)}
        table=eight.build(text,tags,(names,paragraphs))
        groups=base+[(name,sorted(tags),table)]
        here=eight.counts(table[sorted(tags).index(key)][sorted(tags).index(key)])
        actual=eight.counts(sum(t[i][i] for _,_,t in groups for i in range(len(t))))
        scores=eight.result(groups,"Block")
        output.append([version," ".join(map(str,skip)) or "-",len(new),here[0],here[7],
                       actual[0],actual[4],scores[1],scores[2],scores[6],scores[7]])
    assert output[0][-1]==11.94661
    print(*output[:4],sep="\n")
    print("Windows",len(output[4:]),sum(r[7]<=output[2][7] for r in output[4:]))
    with (grid.ROOT/"meaning/labels-pool.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("method skip labels local common one three frequent expected percent eight".split())
        w.writerows(output)
    print(len(output))


if __name__=="__main__":
    main()
