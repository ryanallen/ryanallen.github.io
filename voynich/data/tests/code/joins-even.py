"""Check the same choices on the even books.

    python tools/joins-even.py sources/corpora SCRATCH
"""
import importlib

if __name__=="__main__":
    importlib.import_module("joins-move").run("joins-even",0)
