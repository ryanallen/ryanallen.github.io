"""Compare the three pairs where the readers' tests differ.

    python tools/whole-differences.py sources/corpora
"""
import csv
import importlib
import grid

wc=importlib.import_module("whole-counts")
q=wc.ink.q


def main():
    copies=[wc.sample(grid.read_voynich())[0],*[wc.sample(wc.readers.read(f,set(wc.ink.keys)))[0]
                                               for f in ("IT2a-n.txt","RF1b-e.txt")]]
    # On f107v, both other readers split a word before the match on each line.
    rows=[]
    for r in grid.read_tsv(grid.ROOT/"meaning/whole-places.tsv"):
        if r["it"]==r["rf"]=="Yes":
            continue
        x,y=r["upper"],r["lower"]
        for tag,lines in zip(["ZL","IT","RF"],copies):
            a,b=lines[x],lines[y]
            shift=int(x=="f107v.43" and tag!="ZL")
            results=[]
            for line,num in [(a,int(r["u"])),(b,int(r["v"]))]:
                words,_,index=q.prepare(line)
                place=num-1+shift
                results.extend([line["locus"]," ".join(words[:place]),words[place],1+index.index((place,0))])
            yes=any(t[-1]==r["words"] for t in q.compare(a,b))
            assert yes==(tag=="ZL" or r[tag.lower()]=="Yes")
            rows.append([tag,*results,"Yes" if yes else "No"])
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/whole-differences.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("reader top before upper start bottom earlier lower next match".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
