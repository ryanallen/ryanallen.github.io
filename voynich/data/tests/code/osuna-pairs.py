"""Compare short and tall strokes on Codex Osuna 12v and in invented pairs.

python tools/osuna-pairs.py PATH_TO_PDF
Use the original World Digital Library 7324 PDF at archive.org/details/codex-osuna.
"""
import csv
import numpy as np
from pathlib import Path
from PIL import Image
import pymupdf
import sys

boxes={
    "Left":(916,937,[(197,225),(231,251),(260,278),(342,364)]),
    "Right":(923,947,[(1000,1029),(1031,1049),(1056,1076),(1136,1158)])}


def pictures(path):
    with pymupdf.open(path) as d:
        assert len(d)==81 and "7324" in d.metadata["subject"]
        page=d[26]
        assert page.rect.width==1208 and page.rect.height==1800
        for side,(top,bottom,spans) in boxes.items():
            for letters,(x,y) in zip(["el","First ch","Next ch","tl"],spans):
                rect=pymupdf.Rect(x,top,y,bottom)
                patch=page.get_pixmap(matrix=pymupdf.Matrix(3,3),colorspace=pymupdf.csGRAY,clip=rect)
                yield side,letters,np.asarray(Image.frombytes("L",(patch.width,patch.height),patch.samples).resize((60,60)))
    v,u=np.mgrid[:60,:60]
    for mode,h1,h2 in [("Even",34,34),("Left tall",45,25),("Right tall",25,45)]:
        for style in ("Sticks","Loops"):
            mask=np.zeros((60,60),bool)
            for x,h in ((15,h1),(45,h2)):
                mask|=(abs(u-x)<=2)&(v>=52-h)&(v<=52)
                if style=="Loops":
                    dist=(u-x-5)**2+(v-(52-h+6))**2
                    mask|=(dist>=16)&(dist<=49)
            yield style,mode,np.where(mask,15,240)


def score(patch,fraction):
    low,high=np.percentile(patch,[5,90])
    ink=patch<low+fraction*(high-low)
    heights=[]
    for half in np.hsplit(ink,2):
        rows=np.nonzero(half.sum(axis=1)>=2)[0]
        assert len(rows)>0
        heights.append(int(rows[-1]-rows[0]+1))
    a,b=heights
    return a,b,round(b/a,3),int(5*b>=6*a)


def main(path):
    root=Path(__file__).resolve().parents[1]
    with (root/"meaning/osuna-pairs.tsv").open("w",encoding="utf8",newline="") as f:
        wr=csv.writer(f,delimiter="\t",lineterminator="\n")
        wr.writerow("which pair shade left right ratio hit".split())
        for which,pair,patch in pictures(path):
            for cutoff in [35,50,65]:
                row=[which,pair,cutoff,*score(patch,cutoff/100)]
                if which in ("Loops","Sticks"):
                    assert row[-1]==(pair=="Right tall")
                print(*row)
                wr.writerow(row)


if __name__=="__main__":
    main(sys.argv[1])
