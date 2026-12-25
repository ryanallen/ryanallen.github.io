"""Which plant names reappear after the heading in Ponzi's composite Latin text?

    python tools/labels-herbal.py sources/corpora
"""
import csv
import random
import re
import grid
import texts_all as t


def chapters():
    data = {}
    for line in (grid.CONTROLS/"alchemical-herbal-ponzi.src").read_text(encoding="utf8").splitlines():
        if line.startswith("@section 2"):
            number = int(re.search(r"\{h(\d+)\}",line)[1])
            data[number] = ([],[])
        elif line.startswith("@section 3"):
            section = int("{tt}" not in line)
        elif line.startswith("  ") and data:
            cleaned = re.sub(r"\{.*?\}"," ",line)
            data[number][section].extend(w for w in map(t.norm,cleaned.split()) if len(w)>1)
    return [(n,title[1:] if title[0]=="herba" else title,body)
            for n,(title,body) in data.items() if body]


def has(name,body):
    return any(body[i:i+len(name)]==name for i in range(len(body)-len(name)+1))


def main():
    entries = chapters()
    rng = random.Random(226)
    for n,name,body in entries:
        if has(name,body):
            i = body.index(name[0])
            print(n,name,body[max(0,i-5):i+4])
    rows = []
    for label,test in (("Whole name",entries),
                       ("One word",[(n,w,b) for n,w,b in entries if len(w)==1 and len(w[0])>=4]),
                       ("More than 20 words",[(n,w,b) for n,w,b in entries
                                               if len(w)==1 and len(w[0])>=4 and len(b)>20])):
        for method in ("Paragraph","Including heading","Mixed paragraph"):
            names = [w for n,w,b in test]
            bodies = [w+b if method=="Including heading" else rng.sample(b,len(b)) if method=="Mixed paragraph"
                      else b for n,w,b in test]
            matrix = [[int(has(name,b)) for b in bodies] for name in names]
            total = sum(matrix[i][i] for i in range(len(names)))
            elsewhere = (sum(map(sum,matrix))-total)/(len(names)-1)
            positions = list(range(len(names)))
            high = 0
            for _ in range(10000):
                rng.shuffle(positions)
                high += sum(row[j] for row,j in zip(matrix,positions))>=total
            rows.append([label,method,len(names),total,f"{elsewhere:.4f}",high])
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/labels-herbal.tsv").open("w",encoding="utf8",newline="") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("kind method names own other high".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
