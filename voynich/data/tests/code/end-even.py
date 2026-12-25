"""Compare the same two settings on even working leaves.

    python tools/end-even.py sources/corpora SCRATCH
"""
import importlib
from pathlib import Path
import sys

if __name__=="__main__":
    importlib.import_module("end-double").run(Path(sys.argv[2]).resolve(),0,range(29500,29512),"end-even")
