"""Compare the three spaces near the same signs on two unmarked working scans."""
import csv
import importlib

import grid
import numpy as np
from PIL import Image

height = importlib.import_module("round-height")
reading = importlib.import_module("plant-readings")

# Measured at the height of the small letters. Each rectangle straddles one gap.
bands = {"f10r.4":(742,763,[(678,752),(895,964),(1040,1105)]),
         "f44v.12":(1274,1296,[(1422,1510),(1644,1742),(1815,1892)])}


def longest(blank):
    ends = np.flatnonzero(np.diff(np.r_[False,blank,False].astype(int))).reshape(-1,2)
    a,b = max(ends,key=lambda e:e[1]-e[0],default=(0,0))
    return a,b-a


def rows():
    pages = {k.split(".")[0] for k in bands}
    assert pages<=set(height.eligible())
    files = height.triples.paths([[(p,) for p in sorted(pages)]])
    assert set(files)==pages
    copies = list(reading.copies(set(bands)))
    for name,(y0,y1,areas) in bands.items():
        with Image.open(files[name.split(".")[0]]) as im:
            pixels = np.asarray(im.convert("L"))
        forms = [data[name] for _,_,data in copies]
        assert len({"".join(line) for line in forms})==1
        split = sum("ctho" in line for line in forms)
        for j,(lo,hi) in enumerate(areas):
            for threshold in (115,130,145):
                for shift in (-4,0,4):
                    band = pixels[y0+shift:y1+shift,lo:hi]
                    start,length = longest(np.all(band>threshold,axis=0))
                    clipped = int(start==0 or start+length==hi-lo)
                    yield [name,split,["chaiin","chcthy","ctho"][j],threshold,y0+shift,y1+shift,
                           lo,hi,lo+start,length,clipped]


if __name__=="__main__":
    data = list(rows())
    with (grid.ROOT/"meaning/plant-space.tsv").open("w",encoding="utf8",newline="") as f:
        wr = csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("line split after threshold top bottom left right start width clipped".split())
        wr.writerows(data)
    for i in range(0,len(data),9):
        print(data[i+4],[(r[-2],r[-1]) for r in data[i:i+9]])
