"""Check gaps inside letters on the second line of the last page.

For the public comparison put note-four-lines.webp from the site's data
directory beside this script and run python note-loops.py. The additional
light exposures use the original photo crops where available. No paint
layer is read. Requires numpy and opencv-python.
"""
import csv
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PHOTO = ROOT / "glyphs/notes/last-page"
BOXES = [
    ("Name, middle", "07-oladabas", (82, 27, 108, 74), (339, 329, 361, 372)),
    ("Name, last", "07-oladabas", (189, 31, 216, 76), (430, 334, 455, 374)),
    ("Multas, last", "09-multos", (161, 29, 190, 72), (640, 332, 664, 369)),
    ("Portas, last", "16-portas", (190, 43, 230, 102), (1218, 345, 1256, 395)),
    ("Name, first", "07-oladabas", (15, 53, 39, 80), (284, 353, 303, 377)),
    ("Name, second", "07-oladabas", (39, 10, 70, 80), (303, 317, 331, 377)),
    ("Name, b", "07-oladabas", (134, 11, 166, 79), (383, 318, 414, 374)),
    ("Multas, l", "09-multos", (99, 0, 131, 66), (586, 306, 613, 364)),
]


def holes(ink):
    # Count light islands cut off from the outside by dark strokes.
    light = np.pad(~ink, 1, constant_values=True).astype(np.uint8)
    _, labels, stats, _ = cv2.connectedComponentsWithStats(light, connectivity=4)
    return sum(int(n >= 4) for k, n in enumerate(stats[:, cv2.CC_STAT_AREA])
               if k and k != labels[0, 0])


def measure(gray, cut):
    low, high = np.percentile(gray, (5, 75))
    ink = gray < low + (high-low)*cut/100
    before = holes(ink)
    # Ignore three columns in the calculation. No picture is written.
    total = gray.shape[1]-2
    lost = 0
    for start in range(total):
        test = ink.copy()
        test[:, start:start+3] = False
        lost += int(holes(test) == 0)
    return before, total, lost if before else "-"


def main():
    ring = np.ones((10, 10), dtype=bool)
    ring[2:8, 2:8] = False
    assert holes(ring) == 1
    assert holes(np.hstack([ring, ring])) == 2
    ring[:3, 4] = False
    assert holes(ring) == 0
    public = ROOT / "web/site/data/note-four-lines.webp"
    if not public.is_file():
        public = Path(__file__).with_name("note-four-lines.webp")
    out = ROOT / "meaning/note-loops.tsv" if PHOTO.is_dir() else Path("note-loops.tsv")
    with out.open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow("letter light level spaces places lost".split())
        for label, stem, box, art in BOXES:
            for light in ["Chart", "blue", "green", "uvglow"]:
                if light != "Chart" and not PHOTO.is_dir():
                    continue
                path = public if light == "Chart" else PHOTO / f"{stem}.{light}.png"
                gray = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
                x, y, end, bottom = art if light == "Chart" else box
                assert gray is not None and end <= gray.shape[1] and bottom <= gray.shape[0]
                for cut in [35, 50, 65]:
                    writer.writerow([label, light, cut, *measure(gray[y:bottom, x:end], cut)])


if __name__ == "__main__":
    main()
