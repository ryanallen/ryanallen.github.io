"""Compare the best next-word gain in separate stretches of readable books."""
from collections import Counter, defaultdict
import csv
import sys
import re
import importlib
from pathlib import Path
import grid
import texts_all

prior = importlib.import_module("plant-word-after")


def old(folder):
    by_lang = defaultdict(list)
    paths = (Path(folder)/"ud2").glob("*.conllu")
    for f in sorted(paths,key=lambda p:("train" not in p.name,p.name)):
        lang = f.name.split("--")[0][3:].rsplit("-",1)[0].replace("_"," ")
        words = by_lang[lang]
        skip,keep = 0,True
        with f.open(encoding="utf8") as inp:
            for l in inp:
                if len(words)>=7200:
                    break
                if not l.strip() or l.startswith("# sent_id"):
                    skip = 0
                if l.startswith("# sent_id") and "Icelandic" in lang:
                    year = re.search(r"(1[0-9]{3})",l)
                    keep = year and int(year[1])<1550
                c = l.split("\t")
                if not keep or len(c)<2:
                    continue
                span = re.fullmatch(r"\d+-(\d+)",c[0])
                if span:
                    skip = int(span[1])
                elif not c[0].isdigit() or int(c[0])<=skip:
                    continue
                w = texts_all.norm(c[1])
                if w:
                    words.append(w)
    return by_lang


def samples(folder):
    for lang,words in old(folder).items():
        yield "UD",lang,words
    for name,pages in texts_all.bible(folder).items():
        yield "Bible",name.removeprefix("Bible, "),[w for p in pages for line in p for w in line][:7200]


def sections(folder):
    for kind,src,words in samples(folder):
        for j in range(0,len(words)-2399,2400):
            yield kind,src,1+j//2400,[words[k:k+40] for k in range(j,j+2400,40)]
    for src,trial,entries in prior.cases():
        if src in ("ZL","IT","RF","Usual","Page"):
            yield "Plants",src,trial,entries


def rows(folder):
    for kind,src,num,entries in sections(folder):
        totals = Counter(w for ws in entries for w in ws)
        tests = list(prior.measure(entries)) if max(totals.values())>=8 else []
        picked = max(tests,key=lambda r:r[7]) if tests else ["-",0,0,"-",0,0,0,0,499,499]
        yield [kind,src,num,len(totals),sum(n==1 for n in totals.values()),len(tests),*picked]


if __name__=="__main__":
    data = list(rows(sys.argv[1]))
    with (grid.ROOT/"meaning/recipe-word-languages.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("kind source run types singles choices word pages groups next uses right common gain same any".split())
        wr.writerows(data)
    for kind in ("UD","Bible","Plants"):
        sub = [r for r in data if r[0]==kind]
        print(kind,len(sub),"no choices",sum(not r[5] for r in sub),"low",sum(r[-3]<=2 for r in sub),
              "high",sum(r[-1]<=24 for r in sub))
        for src in sorted(set(r[1] for r in sub)):
            scores = [r[-3] for r in sub if r[1]==src]
            if min(scores)<=2 or kind!="Bible":
                print(src,scores)
