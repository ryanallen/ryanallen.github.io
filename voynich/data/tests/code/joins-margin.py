"""Compare observed excess above the swap average in complete fake books.

    python tools/joins-margin.py sources/corpora
"""
import csv
import grid


def main():
    raw=grid.read_tsv(grid.ROOT/"meaning/joins-both.tsv")
    out=[]
    for letter in "tk":
        data=[r for r in raw if r["letter"]==letter and r["text"]!="Add a tall sign"]
        sections=sorted({r["section"] for r in data if r["text"]=="ZL" and int(r["used"])})
        for omit in ["None",*sections]:
            books={r["text"]:[] for r in raw if r["text"]!="Add a tall sign"}
            for r in data:
                if r["section"]!=omit:
                    books[r["text"]].append(r)
            assert len(books)==49
            for key,avg in [("short","avg"),("whole","mean")]:
                stats={}
                for name,book in books.items():
                    n=sum(int(r["used"]) for r in book)
                    used=sum(int(r[key]) for r in book)
                    base=round(sum(float(r[avg]) for r in book),4)
                    stats[name]=(n,used,base,round(used-base,4))
                n,count,mean,delta=stats.pop("ZL")
                vals=[v for v in stats.values() if v[0]]
                higher=sum(d>=delta for m,a,b,d in vals)
                rate=sum(round(d*n,4)>=round(delta*m,4) for m,a,b,d in vals)
                out.append([letter,key,omit,n,count,mean,delta,round(100*delta/n,2),len(vals),higher,rate])
                print(*out[-1])
    with (grid.ROOT/"meaning/joins-margin.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("letter form omit usable seen expected extra rate books above normalized".split())
        w.writerows(out)
    print(len(out))


if __name__=="__main__":
    main()
