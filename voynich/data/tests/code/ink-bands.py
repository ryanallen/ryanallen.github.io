"""Is the ink of the notes like the ink of the main text? The 2014 multispectral photos, band by band.

    python voynich/tools/ink-bands.py

For a patch of writing: the darkest 3 in 100 pixels in blue light (450 nm) are taken as ink and the middle of the rest as bare parchment.
In each band, how much light the ink soaks up next to the parchment (minus the log of ink over parchment, 0 is none). Iron-gall ink fades toward the infrared; how fast is a property
of the ink. Each row is one patch: the share of its blue-light darkness left at each longer wavelength. Patches are boxes picked by eye on
the photo as it lies (some pages were photographed upside down), given in the photo's own pixels. Writes meaning/ink-bands.tsv.
"""
import glob, pathlib, sys
import numpy as np
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parents[1]
BANDS = [("450", "MB450RB_001"), ("470", "MB470LB_002"), ("505", "MB505CN_003"), ("535", "MB535GN_004"), ("570", "MB570AM_005"), ("625", "MB625RD_006"), ("700", "MB700IR_008"), ("735", "MB735IR_009"), ("780", "MB780IR_010"), ("870", "MB870IR_011"), ("940", "MB940IR_012")]
S = 8.176  # the boxes below were read off previews 750 wide
P = lambda *b: tuple(int(v * S) for v in b)
Q = lambda *b: tuple(int(v * 12.264) for v in b)  # and these off previews 500 wide
PATCHES = [
    ("116v", "the note, line 1 (pox leber)", "note", (2410, 600, 4150, 810)),
    ("116v", "the note, line 2 (the prison line)", "note", (2490, 960, 6050, 1090)),
    ("116v", "the note, line 3 (six marix morix)", "note", (2490, 1110, 4890, 1240)),
    ("116v", "the note, line 4, the German words", "note", (3050, 1280, 4344, 1400)),
    ("116v", "the note, line 4, the two Voynich words", "Voynich words in the note", (2541, 1280, 2993, 1400)),
    ("017r", "the line above the plant (mallier)", "note", P(365, 848, 535, 872)),
    ("017r", "the page number 17", "page number", P(195, 838, 232, 875)),
    ("017r", "main text, three lines", "main text", P(300, 770, 690, 832)),
    ("071r", "the month name", "month name", P(372, 452, 424, 480)),
    ("071r", "the page number 71", "page number", P(140, 822, 188, 852)),
    ("071r", "ring text, outer", "main text", P(440, 225, 555, 262)),
    ("071r", "ring text, middle", "main text", P(300, 318, 400, 347)),
    ("001r", "main text, four lines", "main text", P(300, 440, 620, 520)),
    ("001r", "main text, four more lines", "main text", P(280, 250, 640, 330)),
    ("008r", "the page number 8", "page number", Q(141, 521, 150, 534)),
    ("008r", "main text", "main text", Q(190, 110, 330, 190)),
    ("026r", "main text", "main text", Q(160, 432, 250, 470)),
    ("047r", "the page number 47", "page number", Q(134, 566, 154, 577)),
    ("047r", "main text", "main text", Q(180, 350, 400, 440)),
    ("070v1", "the page number 70", "page number", Q(411, 561, 422, 570)),
    ("093r", "the page number 93", "page number", Q(92, 551, 109, 568)),
    ("093r", "main text", "main text", Q(310, 203, 420, 333)),
    ("102v1", "main text", "main text", Q(190, 225, 450, 300)),
]


def band(page, key):
    f = glob.glob(str(ROOT / f"sources/multispectral/Raw_TIFFs/Voynich_{page}/*{key}_F.tif"))[0]
    return np.rot90(np.asarray(Image.open(f)).astype(float), 1)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = [("page", "patch", "kind of writing", "ink pixels", "how much darker than parchment in blue light", *(f"left at {b} nm" for b, _ in BANDS[1:]), "left at 625 nm, the darkest third of the ink", "left at 625 nm, the lightest third")]
    cache = {}
    for page, name, kind, (x0, y0, x1, y1) in PATCHES:
        if page not in cache:
            cache.clear()
            cache[page] = [band(page, k) for _, k in BANDS]
        B = [b[y0:y1, x0:x1] for b in cache[page]]
        blue = B[0]
        ink = blue <= np.percentile(blue, 3)
        rest = blue[~ink]
        par = (blue >= np.percentile(rest, 40)) & (blue <= np.percentile(rest, 80))
        # how much light the ink soaks up (minus the log of ink over parchment): its share left in each band doesn't depend on how thick the ink lies
        c = [-np.log(b[ink].mean() / b[par].mean()) for b in B]
        heavy = blue <= np.percentile(blue, 1)
        light = ink & ~(blue <= np.percentile(blue, 2))
        split = [(-np.log(B[5][m].mean() / B[5][par].mean())) / (-np.log(blue[m].mean() / blue[par].mean())) for m in (heavy, light)]
        rows.append((page, name, kind, int(ink.sum()), f"{c[0]:.3f}", *(f"{v / c[0]:.2f}" for v in c[1:]), f"{split[0]:.2f}", f"{split[1]:.2f}"))
        print(*rows[-1], sep="\t", flush=True)
    (ROOT / "meaning/ink-bands.tsv").write_text("# written by tools/ink-bands.py\n" + "\n".join("\t".join(map(str, q)) for q in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
