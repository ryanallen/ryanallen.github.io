"""Test the same marks read as writing or as a number.

    python tools/room-digits.py sources/corpora
"""
import csv
import cv2
import grid
import importlib
import numpy as np

hard=importlib.import_module("room-hard")
m=hard.m


def draw(text,gap,baseline):
    mask=np.zeros((200,510),np.uint8)
    for x in range(60,301,20):
        mask[85:120,x:x+6]=1
    if text=="Strokes":
        for x in range(305+gap,305+gap+60,20):
            mask[baseline-34:baseline+1,x:x+6]=1
    else:
        cv2.putText(mask,text,(305+gap,baseline),cv2.FONT_HERSHEY_SIMPLEX,1,1,3)
    g=m.end(mask,100,40)
    counts=mask[87:123].sum(axis=0)
    valid=np.flatnonzero(np.convolve((counts>=5).astype(int),[1,1,1],mode="valid")==3)
    d=int(valid[-1])+2
    right=int(np.flatnonzero(mask.any(axis=0))[-1])
    return d,g,right


def main():
    rows=[]
    prior={r[2]:r for r in hard.controls()}
    for text in ("21","107","108","111","Strokes"):
        for gap in (20,60,100):
            for baseline in range(50,151,5):
                a,b,x=draw(text,gap,baseline)
                agrees="Yes" if abs(a-b)<=5 else "No"
                if text=="21" and gap==60:
                    assert [agrees,abs(a-305),abs(b-305)]==[prior[baseline][i] for i in (7,9,10)]
                rows.append([text,gap,baseline,x,a,b,agrees,abs(b-305),abs(b-x)])
    for gap in (None,20,60,100):
        for tag in ("21","107","108","111","Strokes"):
            batch=[r for r in rows if r[0]==tag and (gap is None or r[1]==gap)]
            ok=[r for r in batch if r[6]=="Yes"]
            print(gap,tag,len(batch),len(ok),sum(r[7]>35 for r in ok),sum(r[8]>35 for r in ok))
    print([r for r in rows if r[0]=="Strokes" and r[2]==120])
    with (grid.ROOT/"meaning/room-digits.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("mark offset height right dark group agree number word".split())
        w.writerows(rows)
    print(len(rows))


if __name__=="__main__":
    main()
