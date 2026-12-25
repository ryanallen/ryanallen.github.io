"""Where the last dark run lands on the most discrepant line per scan.

    python tools/room-marks.py sources/corpora

Observations are visual judgments about single examples. No labels are
inferred for the remaining lines.
"""
import csv
import importlib
from statistics import median

ink = importlib.import_module("room-ink")
grid = ink.grid
observations = {
    "f80v.3":"Pattern under a blue band", "f84r.30":"Shadow beyond the writing",
    "f111v.4":"Fold", "f104v.10":"Writing lower in the strip",
    "f103v.5":"Writing", "f80r.25":"Long curved outline beside the text",
    "f115v.4":"Gutter", "f81v.3":"Small spot",
    "f17v.11":"Green leaf", "f104r.16":"Mark at the far edge",
    "f116r.2":"Mark past the fold", "f76v.10":"Edge of the leaf",
    "f107v.2":"Writing", "f115r.17":"Dark spot", "f24r.14":"Green outline",
    "f58r.3":"Small spot", "f103r.9":"Stained margin",
    "f107r.1":"Page number", "f108r.1":"Page number", "f108v.24":"Edge of the leaf",
    "f111r.1":"Page number", "f112v.9":"Unclear", "f58v.3":"Writing",
    "f75v.46":"Writing lower in the strip", "f79v.3":"Small spot", "f83r.15":"Writing",
    "f83v.3":"Writing", "f76r.21":"Writing lower in the strip", "f78v.13":"Writing",
    "f79r.10":"Writing", "f43v.8":"Writing"
}


def main():
    with (grid.ROOT/"meaning/room-ink.tsv").open(encoding="utf8") as f:
        data = list(csv.DictReader(f,delimiter="\t"))
    keys = sorted(set(r["page"] for r in data))
    allowed = ink.selected()
    assert set(keys)<=allowed and len(keys)==31
    coord = ink.b.boxes(keys)
    out = []
    for key in keys:
        rows = [r for r in data if r["page"]==key]
        worst = sorted(rows,key=lambda r:float(r["darker"]))[-1]
        gaps = [median(abs(int(r["dark"])-int(o["box"]))/float(r["width"])
                       for o in rows if o!=r) for r in rows]
        ends,width = ink.rows(key,coord[key])
        shifted = [(l,x,(y+ends[i+1][2])/2) for i,(l,x,y) in enumerate(ends[:-1])
                   if 1.4*width<=ends[i+1][2]-y<=3.8*width]
        between = list(ink.scan(key,shifted,width))
        hits = sum(z is not None and abs(z-x)<=width for l,x,u,z in between)
        own = sum(float(r["darker"])<=1 for r in rows)
        paired = sum(float(r["darker"])<=1 for r in rows if any(v[0]==r["line"] for v in between))
        out.append([key,worst["line"],observations[worst["line"]],worst["box"],worst["dark"],
                    worst["darker"],own,sum(x<=1 for x in gaps),len(between),paired,hits])
    assert set(observations)==set(r[1] for r in out)
    print(len(out),[sum(r[i] for r in out) for i in range(6,11)])
    with (grid.ROOT/"meaning/room-marks.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("page line mark box dark gap own other pairs here between".split())
        writer.writerows(out)


if __name__=="__main__":
    main()
