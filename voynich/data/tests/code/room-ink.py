"""Compare right edges with dark marks in a fixed strip of each single scan.

    python tools/room-ink.py sources/corpora

No tracing files are read or written.
"""
import csv
import importlib
import statistics as st
import cv2
import numpy as np

b = importlib.import_module("stack-boxes")
grid = b.grid


def selected():
    with (grid.ROOT/"meaning/room-steady.tsv").open(encoding="utf8") as f:
        keys = {r["page"] for r in csv.DictReader(f,delimiter="\t")
                if r["phase"]=="Voynich" and r["passed"]=="1"}
    meta = {r["page"] for r in grid.read_tsv(grid.HOLDOUT) if r["set"]=="development"}
    assert keys<=meta and len(keys)==33
    return keys


def rows(key,coord):
    widths,ends = [],[]
    for raw in (grid.TEXT/(key+".txt")).read_text(encoding="utf8").splitlines():
        if "<->" in raw:
            continue
        for r in grid.read_page(key,raw,{}):
            if r["unit"]!="P" or r["sequence"] or r["end"]:
                continue
            words = grid.words_of(r["body"],False)
            if len(words)<3:
                continue
            last = coord.get((r["locus"],len(words)))
            if not last or last[0]!=words[-1]:
                continue
            for j,word in enumerate(words[1:-1],2):
                box = coord.get((r["locus"],j))
                if box and box[0]==word:
                    n = len(b.edge.signs({"body":word}))
                    if n:
                        widths.append((box[2]-box[1])/n)
            ends.append((r["locus"],last[2],last[3]))
            if len(ends)==12:
                return ends,st.median(widths)
    raise ValueError(key)


def scan(key,ends,width):
    directory = grid.ROOT/"sources/yale/pages"
    path, = [p for p in directory.glob("*-"+key+".jpg") if p.name.split("-",1)[1]==key+".jpg"]
    im = cv2.imread(str(path),0)
    # The same range across the page for all twelve lines. No individual
    # horizontal box position enters the search after choosing this strip.
    rail = round(st.median(v[1] for v in ends))
    left,right = max(0,round(rail-9*width)), min(im.shape[1],round(rail+4*width))
    strip = im[:,left:right]
    bg = cv2.medianBlur(cv2.resize(strip,None,fx=.125,fy=.125,interpolation=cv2.INTER_AREA),31)
    bg = cv2.resize(bg,(strip.shape[1],strip.shape[0]))
    dark = cv2.subtract(bg,cv2.GaussianBlur(strip,(0,0),1.2))
    for loc,x,y in ends:
        lo,hi = max(0,round(y-.33*width)),round(y+.57*width)
        mask = dark[lo:hi]
        out = []
        for threshold in (15,25):
            counts = ((mask>threshold)&(bg[lo:hi]>110)).sum(axis=0)
            valid = np.flatnonzero(np.convolve((counts>=max(3,round(.12*width))).astype(int),[1,1,1],mode="valid")==3)
            out.append(left+int(valid[-1])+2 if len(valid) else None)
        yield (loc,x,*out)


def main():
    keys = selected()
    coord = b.boxes(keys)
    pages = grid.read_tsv(grid.ROOT/"pages/text-pages.tsv")
    allowed = [k for k in keys if [p["page"] for p in pages if k in p["images"].split(";")]==[k]
               and any(p["page"]==k and p["images"]==k for p in pages)]
    assert len(allowed)==31
    data = []
    for key in sorted(allowed):
        ends,width = rows(key,coord[key])
        here = list(scan(key,ends,width))
        assert len(here)==12
        for loc,x,u,v in here:
            errors = [abs(z-x)/width if z is not None else None for z in (u,v)]
            wrong = [abs(z-r[1])/width for r in here if r[0]!=loc for z in [u] if z is not None]
            data.append([key,loc,x,u,v,f"{width:.2f}",*[f"{val:.3f}" if val is not None else "Missing"
                        for val in (*errors,st.median(wrong) if wrong else None)]])
    for i in (6,7,8):
        values = [float(r[i]) for r in data if r[i]!="Missing"]
        print(i,len(values),st.median(values),sum(x<=.5 for x in values),sum(x<=1 for x in values))
    print("Agree",sum(r[3] is not None and r[4] is not None and abs(r[3]-r[4])/float(r[5])<=.25 for r in data))
    with (grid.ROOT/"meaning/room-ink.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("page line box faint dark width error darker wrong".split())
        writer.writerows(data)


if __name__=="__main__":
    main()
