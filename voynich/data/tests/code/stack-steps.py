"""How much room is left between two marks on the source frame?

    python tools/stack-steps.py sources/corpora
"""
import csv
import importlib
import json
from math import gcd

frame = importlib.import_module("stack-frame")
grid = frame.grid


def ruler(xs):
    values = sorted(set(xs))
    assert len(values)>1
    diff = [y-x for x,y in zip(values,values[1:])]
    step = gcd(*diff)
    assert step>0
    return len(values), min(diff), step


def main():
    assert ruler([10,13,13,22])==(3,3,3)
    assert ruler([0,4,9])==(3,4,1)
    with (grid.ROOT/"meaning/stack-frame.tsv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f,delimiter="\t"))
    frame.w.b.boxes([r["page"] for r in rows])
    out = []
    for r in rows:
        key = r["page"]
        _,boxes = json.loads((frame.base/f"{key}.js").read_text(encoding="utf8"))
        n,smallest,step = ruler([x for t,x,y,w,h in boxes])
        diff = abs(int(r["upper"])-int(r["lower"]))
        width = float(r["width"])
        low = max(0,diff-step)/width
        high = (diff+step)/width
        out.append([key,len(boxes),n,smallest,step,r["width"],f"{step/width:.3f}",
                    f"{low:.3f}",f"{high:.3f}",r["near"],r["raw"]])
        print(*out[-1])
    with (grid.ROOT/"meaning/stack-steps.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("page boxes distinct smallest unit width share low high near equal".split())
        writer.writerows(out)


if __name__=="__main__":
    main()
