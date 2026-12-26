"""Compare three star pages to each of the other possible groups of three."""
import importlib
from itertools import islice, combinations

home = importlib.import_module("plant-star-home")


def rows():
    for src,_,pages,groups in islice(home.bath.samples(),3):
        comp = home.comparisons(pages,groups)
        for trio in combinations(comp[0],3):
            yield [src,",".join(trio),len(set(trio)&set(groups["T2"])),*home.measure(comp,trio)]


if __name__=="__main__":
    data = list(rows())
    assert len(data)==660
    home.save("plant-star-home-groups","source pages overlap home away baths extra over",data)
    for target in (r for r in data if r[2]==3):
        print(*target)
        for k in (0,1,2,3):
            sub = [r for r in data if r[0]==target[0] and r[2]==k]
            print(k,len(sub),[sum(r[i]<=target[i] if i<6 else r[i]>=target[i] for r in sub) for i in range(3,8)])
