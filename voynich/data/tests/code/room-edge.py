"""Compare two first words with a known or estimated right edge in nonsense.

    python tools/room-edge.py sources/corpora
"""
import csv
import importlib
import random
import statistics as st

grid = importlib.import_module("stack-check").grid


def make(rng,drift):
    def word():
        return tuple(rng.choice((6,10,14)) for _ in range(1+sum(rng.randrange(2) for _ in range(7))))
    caps,rows = [],[]
    pending = word()
    for _ in range(16):
        cap = 450+rng.randint(-drift,drift)*10
        line = []
        used = 0
        while used+sum(pending)<=cap:
            used += sum(pending)+10
            line.append(pending)
            pending = word()
        assert len(line)>=2
        caps.append(cap/10)
        rows.append(line)
    return caps,rows


def compare(gaps,pairs):
    assert len(gaps)==len(pairs)>1
    def vote(gap,pair):
        a,b = pair
        return int(a>gap>=b)-int(b>gap>=a)
    actual = [vote(gap,p) for gap,p in zip(gaps,pairs)]
    alternative = [(sum(vote(gap,p) for p in pairs)-x)/(len(pairs)-1) for gap,x in zip(gaps,actual)]
    return [sum(v>0 for v in actual),sum(v<0 for v in actual),sum(alternative),len(gaps)]


def test(caps,rows,how,known):
    def width(w):
        return len(w) if how=="Count signs" else sum(w)/10
    rounded = (lambda x:round(x*3)/3) if how=="Round to thirds" else (lambda x:x)
    lengths = [rounded(sum(map(width,line))+len(line)-1) for line in rows]
    pairs = [(rounded(width(a)),rounded(width(b))) for a,b,*_ in rows[1:]]
    gaps = []
    for i,n in enumerate(lengths[:-1]):
        others = sorted(lengths[:i]+lengths[i+2:])
        cap = caps[i] if known else others[int(.9*(len(others)-1))]
        gaps.append(round(cap-n-1,8))
    return compare(gaps,[(round(a,8),round(b,8)) for a,b in pairs])


def main():
    assert compare([2,4],[(4,1),(3,5)])[:2]==[1,1]
    data = []
    for change in (0,2,5):
        for seed in range(20400,20408):
            rng = random.Random(seed)
            books = [make(rng,change) for _ in range(80)]
            for how in ("Full widths","Round to thirds","Count signs"):
                for known in (True,False):
                    for mix in (False,True):
                        scores = []
                        for caps,rows in books:
                            order = rows[::2]+rows[1::2] if mix else rows
                            edges = caps[::2]+caps[1::2] if mix else caps
                            scores.append(test(edges,order,how,known))
                        a,b,other,n = map(sum,zip(*scores))
                        if known and how=="Full widths" and not mix:
                            assert b==0
                        data.append([change,seed,how,"Known" if known else "Estimated",
                                     "Every other line" if mix else "In order",n,a,b,
                                     f"{100*other/n:.4f}",f"{100*(a-b-other)/n:.4f}"])
    for change in (0,2,5):
        for how in ("Full widths","Round to thirds","Count signs"):
            print(change,how,[round(st.mean(float(r[-1]) for r in data
                  if r[0]==change and r[2]==how and r[3]==k and r[4]==m),3)
                  for k in ("Known","Estimated") for m in ("In order","Every other line")])
    with (grid.ROOT/"meaning/room-edge.tsv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow("change seed ruler edge order lines first second mixed extra".split())
        writer.writerows(data)


if __name__=="__main__":
    main()
