"""Favor an earlier spelling only when this sheet already has a varied page."""
import importlib

import grid

borrow = importlib.import_module("star-borrow")
code = borrow.code.replace("same && other &&", "same && same.rich && other &&").replace(
    "previous.unshift({sheet:p[1],counts});",
    "previous.unshift({sheet:p[1],counts,rich:page.flat().length>=200 && new Set(page.flat().slice(0,200)).size>=160});")
assert "same.rich" in code and "rich:" in code


if __name__=="__main__":
    data = list(borrow.rows(code))
    ref = list(grid.read_tsv(grid.ROOT/"meaning/star-borrow.tsv"))
    assert len(data)==len(ref)
    for r,old in zip(data,ref):
        if r[0] in ("Book","Usual"):
            assert list(map(str,r))==list(old.values())
    print("Changed scores", [sum(r[4:]!=s[4:] for r,s in zip(data[j::3],data[1::3])) for j in (2,3)])
    borrow.save(data,"star-select")
