"""Keep accented letters and internal apostrophes in the Italian recipes."""
import csv
import importlib
import random
import re

import grid

freq = importlib.import_module("plant-frequent")


def read(raw):
    lines = raw.split("Finito di stampare")[0].splitlines()
    out = []
    carry = ""
    for line in lines[lines.index("I."):]:
        s = line.strip()
        if re.fullmatch(r"[IVXLC]+\.",s):
            continue
        if re.fullmatch(r"[A-Z]",s):
            carry = s
            continue
        if not s:
            continue
        s = (carry+s).lower().replace("j","i").replace("v","u").replace("’","'")
        carry = ""
        out.extend(re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)*",s))
    assert not carry and {"bronça","meça","è","spetie"}<=set(out)
    return out


def samples(t,w):
    pages,_,_ = freq.direction.layouts(t,w)
    raw = (grid.CONTROLS/"ricette-raw.txt").read_text(encoding="utf8")
    old = sum(1 for line in grid.read_ricette(raw) for u in grid.words_of(line["body"],False) if "?" not in u)
    words = read(raw)
    length = sum(len(page) for page,_ in pages)
    assert old>length and len(words)>length
    for seed in range(635001,635021):
        rng = random.Random(seed)
        start = rng.randrange(old-length+1)
        i = round(start*(len(words)-length)/(old-length))
        plain,mixed = {},{}
        for page,_ in pages:
            part = words[i:i+len(page)]
            plain.update(zip(page,part,strict=True))
            rng.shuffle(part)
            mixed.update(zip(page,part,strict=True))
            i += len(page)
        yield "ItalianRows",seed,plain
        yield "ItalianMixed",seed,mixed


if __name__=="__main__":
    t,w,_ = freq.direction.ends.visitor.context()
    score = freq.measure(t,w)
    data = [score(*r) for r in samples(t,w)]
    with (grid.ROOT/"meaning/plant-accents.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow(freq.header)
        wr.writerows(data)
    freq.report(data)
