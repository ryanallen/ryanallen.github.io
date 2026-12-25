"""Compare visible spaces at the same places in eight photographed words.

    python tools/first-gaps.py sources/corpora
"""
import csv
import importlib
import grid
nb=importlib.import_module("first-neighbors")

# Yale image, left and top of viewport, then pairs of estimated horizontal
# edges on a 2x display including the 3 px margin. Use main bodies, ignoring
# descenders below them and stray dots between the two complete words.
views={
    "f112r.21":(1006268,270,1470,164,183,230,246,287,318,615,700),
    "f80v.32":(1006219,795,2350,123,148,190,205,241,257,453,548),
    "f83v.18":(1006225,642,1775,178,218,261,265,319,347,615,713),
    "f78r.31":(1006214,340,2273,142,149,196,210,254,274,565,640),
    "f83r.20":(1006224,395,1542,159,175,220,235,281,305,568,635),
    "f83r.21":(1006224,395,1542,142,161,210,225,264,272,522,576),
    "f111v.17":(1006267,589,1032,120,140,176,188,222,232,430,486),
    "f80r.14":(1006218,245,678,124,145,183,191,223,242,436,545),
}


def main():
    import json
    manifest=json.loads((grid.ROOT/"sources/yale/manifest.json").read_text(encoding="utf8"))
    rows=[]
    for r in grid.read_voynich():
        if r["page"] not in nb.pages or r["unit"]!="P" or r["sequence"]:
            continue
        first=r["body"].split(".")[0]
        w=grid.words_of(r["body"],False)
        if not w or w[0] not in ("solkain","solkeedy"):
            continue
        key=r["locus"]
        img,x,y,*edges=views[key]
        source=next((grid.ROOT/"sources/yale/pages").glob("*-"+r["page"]+".jpg"))
        item=manifest["items"][int(source.name[:3])-1]
        assert str(img)==item["id"].split("/")[-1],(key,item["id"])
        gaps=[round((b-a)/2) for a,b in zip(edges[::2],edges[1::2])]
        rows.append([key,img,x,y,first,w[1],*gaps])
    assert len(rows)==len(views)
    print(*rows,sep="\n")
    with (grid.ROOT/"meaning/first-gaps.tsv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("line image left top word next afters aftero afterl end".split())
        w.writerows(rows)


if __name__=="__main__":
    main()
