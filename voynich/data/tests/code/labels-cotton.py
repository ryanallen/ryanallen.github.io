"""Check plant names in British Library Cotton Vitellius C III.

    python tools/labels-cotton.py sources/corpora

Manual name concordance. Check contents 14v and 15r against 41r to 47v
in the Library viewer. Numbering follows T. O. Cockayne, Leechdoms vol. 1.
Fields are number, leaf, first contents name, English contents name, label,
names in words 1-10 and 11-20, comment. Exclude uncertain readings by field.
The last two name fields record candidates only, not continuous text.
Wynn is w, a barred u for final um is expanded, 7 is a word. Count compounds
in the list as in the shown readings. Keep changes in endings and vowels.
"""
import csv
import random
import grid


DATA="""69|41r|?|-|nymfete|-|nymfete|Faint red name
70|41r|?|clæfre|clæfre|-|-|Torn across the names
71|41r|-|-|-|isatis|-|No separate red heading
72|41v|scordea|-|-|scordean|-|Last letter differs
73|41v|uerbascus|?|felt wyrt?|uerbascum|-|Doubtful endings on English name
74|42r|heraclea|-|-|-|heraclean|End changes
75|42r|cæledonia?|?|?|-|-|Holes through the line
76|42v|solata|solosæte|?|solate|solosæte|End changes
77|42v|senecio|grunde swylige|grunde swylige|senecio grunde swylige|-|Name around the stem
78|43r|filix|fearn|fern|filice|fearn|Missing a in picture
79|43r|gramen|cwice|cwice|gramen|cwice|Continues on 43v
80|43v|gladiolum|glædene|glædene|-|gladiolum|English follows the cut
81|43v|?|?|boðen|ros marim boþen|-|Faint list and different th
82|44r|pastinaca siluatica|feld moru|feld moru|pastinace siluatice feld|moru|English crosses cut
83|44r|?|dolh rune|dolh rune?|perdicalis dolh rune|-|Shortened red name
84|44v|mercurialis|cedelc|cedelc|mercurialis|cedelc|Word split by drawing
85|44v|radiola|efor fearn|efor fearn|radiolum efor fearn|-|End changes
86|45r|?|wudu ceruille|wudu ceruille|-|wudu cerfillan|Different ending
87|45r|sabina|sauinæ|sauine|-|-|Name at edge of cut, skip
88|45v|canis caput|hundes heafod|hundes heafod|-|canis caput hundes heafod|Two words
89|45v|?|bremel|bræmel|-|bremel|Different vowel in picture
90|46r|?|?|gearwe|millefolium gearwe|-|Faded red letters
91|47r|-|-|rude|-|rutam rudan|No separate red heading
92|47v|mentastrus|-|-|mentastrum|-|Picture on 47r
93|47v|ebulus|weal wyrt?|?|-|ebulum ællen wyrte|Two possible labels"""
N=5000


def has(words,name):
    k=len(name)
    return int(any(words[i:i+k]==name for i in range(len(words)-k+1)))


def usable(name):
    return name!="-" and "?" not in name


def read():
    items=[line.split("|") for line in DATA.splitlines()]
    assert [int(r[0]) for r in items]==list(range(69,94))
    return items


def rows():
    rng=random.Random(226)
    items=read()
    for r in items:
        yield r+["-"]*7
    for j,source in enumerate(("First","English","Drawing"),2):
        group=[r for r in items if usable(r[j]) and r[0] not in ("70","75","87")]
        for size in ("All","One long word"):
            use=[r for r in group if size=="All" or (" " not in r[j] and len(r[j])>=4)]
            names=[r[j].split() for r in use]
            full=[[w for a in r[5:7] if usable(a) for w in a.split()] for r in use]
            late=[r[6].split() if usable(r[6]) else [] for r in use]
            assert all(len(w)<=20 for w in full)
            for how,body in [("Opening",full),("Second ten",late),
                             ("Name put in",[n+w for n,w in zip(names,full)])]:
                matrix=[[has(b,n) for b in body] for n in names]
                k=len(names)
                hits=[i for i in range(k) if matrix[i][i]]
                score=len(hits)
                other=sum(sum(row) for row in matrix)-score
                order=list(range(k))
                over=0
                for _ in range(N):
                    rng.shuffle(order)
                    over+=sum(row[q] for row,q in zip(matrix,order))>=score
                yield [source,size,how,"-","-","-","-"," ".join(use[i][0] for i in hits) or "-",
                       k,score,other,k*(k-1),N,over,"-"]
            # Scatter just the recorded names among nonsense. Padding is arbitrary.
            mixed=0
            for _ in range(N):
                total=0
                for n,w in zip(names,full):
                    fake=w+["*"]*(20-len(w))
                    rng.shuffle(fake)
                    total+=has(fake,n)
                mixed+=total
            yield [source,size,"Scrambled"]+["-"]*5+[len(names),"-","-","-",N,"-",mixed/N]


def main():
    assert has(["a","b","c"],["a","b"]) and not has(["a","b","c"],["a","c"])
    assert not has(["fern"],["fearn"])
    with (grid.ROOT/"meaning/labels-cotton.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("id page first english picture early late note names hit other pairs tries high mixed".split())
        for r in rows():
            assert len(r)==15
            w.writerow(r)
            if not r[0].isdigit():
                print(*r)


if __name__=="__main__":
    main()
