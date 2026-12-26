"""Count the effects of editorial notes and a second paragraph on word placement."""
import csv
import importlib
import grid
import formula

groups = importlib.import_module("plant-four-headings")
prior = importlib.import_module("plant-letter-latin")


def rows():
    raw = [[w for l in e["lines"] for w in l] for e in formula.alchemical_entries()]
    bodies = [body for _,body in groups.text()]
    assert len(raw)==len(bodies)==98
    ids = [k for k,ws in enumerate(raw) if len(ws)>=40]
    assert ids==[k for k,ws in enumerate(bodies) if len(ws)>=40]
    ids = ids[:60]
    changes = [str(i+1) for i in ids if raw[i]!=bodies[i]]
    with (grid.ROOT/"meaning/plant-letter-latin.tsv").open(encoding="utf8") as f:
        saved = list(csv.DictReader(f,delimiter="\t"))
    for part,sl in [("Start",slice(40)),("End",slice(-40,None))]:
        affected = [str(i+1) for i in ids if raw[i][sl]!=bodies[i][sl]]
        for test in ("All","Last","First"):
            prev = [r for r in saved if r["part"]==part and r["test"]==test]
            old = next(float(r["right"]) for r in prev if r["source"]=="Latin prose")
            for label,sample in (("First",raw),("Body",bodies)):
                a = prior.measure([sample[i][sl] for i in ids],test)
                if label=="First":
                    assert a[4]==old
                yield [part,test,label," ".join(changes)," ".join(affected) or "-",a[2],a[3],a[4],
                       round(a[4]-old,5),a[5],a[7],sum(int(r["trial"])>0 and float(r["right"])>=a[4] for r in prev)]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-latin-notes.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("part test reader chapters changed pairs words right change mixed matches fakes".split())
        wr.writerows(data)
    for r in data:
        print(*r)
