"""Were the rings drawn with a compass? (Claudio, on the old mailing list, 3 August 2003.)

    python voynich/tools/circle-centers.py

On a page with rings, each ring's line is followed all the way round and a circle is fitted to it. A compass gives rings that share one
center and stay round to a hair. A hand gives centers that wander and a line that wobbles. For each ring: its radius, how far its center
is from the middle of all the centers (as a share of the largest ring's radius), and how much the line strays from a true circle (as a
share of its own radius). The photos are the 2014 multispectral ones, blue light, a quarter size. Writes meaning/circle-centers.tsv.
"""
import glob, pathlib, sys
import numpy as np
from PIL import Image
from scipy import ndimage
ROOT = pathlib.Path(__file__).resolve().parents[1]
# page, a first guess at the center and the largest radius to look out to, in pixels of the photo as it lies (turned a quarter turn)
PAGES = [("071r", (3300, 4040), 2560), ("070v1", (3680, 3130), 2560)]
Q = 4


def page(p):
    f = glob.glob(str(ROOT / f"sources/multispectral/Raw_TIFFs/Voynich_{p}/*MB450RB_001_F.tif"))[0]
    a = np.rot90(np.asarray(Image.open(f)).astype(float), 1)
    a = a[::Q, ::Q]
    return ndimage.gaussian_filter(a, 1) / ndimage.gaussian_filter(a, 25)  # ink against the parchment near it


def polar(a, cx, cy, rmax, n=1440):
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = np.arange(20, rmax)
    x = cx + r[None] * np.cos(th[:, None])
    y = cy + r[None] * np.sin(th[:, None])
    return ndimage.map_coordinates(a, [y, x], order=1, mode="nearest"), th, r


def fit(x, y):
    A = np.c_[2 * x, 2 * y, np.ones(len(x))]
    c, *_ = np.linalg.lstsq(A, x * x + y * y, rcond=None)
    return c[0], c[1], np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = [("page", "ring", "radius, in pixels of the full photo", "angles where the line was found (%)", "center off from the middle of the centers (% of the largest radius)", "line strays from a true circle (% of its radius)")]
    for p, (cx, cy), rmax in PAGES:
        a = page(p)
        cx, cy, rmax = cx / Q, cy / Q, rmax // Q
        best = None
        for x in np.arange(cx - 80, cx + 81, 8):  # a rough search first: the center where the rings show most sharply
            for y in np.arange(cy - 80, cy + 81, 8):
                d = (polar(a, x, y, rmax, 360)[0] < 0.95).mean(0)[100:]
                s = np.sort(d)[-8:].sum()
                if best is None or s > best[0]:
                    best = (s, x, y)
        cx, cy = best[1], best[2]
        for _ in range(3):  # settle the center on the strongest rings
            P, th, r = polar(a, cx, cy, rmax)
            dark = (P < 0.95).mean(0)
            dark[:100] = 0  # the animal in the middle is not a ring
            peaks = [i for i in range(3, len(r) - 3) if dark[i] == dark[i - 3:i + 4].max() and dark[i] > 0.3]
            peaks = [i for k, i in enumerate(peaks) if k == 0 or i - peaks[k - 1] > 6]
            rings = []
            for i in peaks:
                band = P[:, max(0, i - 5):i + 6]
                j = band.argmin(1)
                ok = band.min(1) < 0.95
                rr = r[max(0, i - 5)] + j
                x, y = cx + rr * np.cos(th), cy + rr * np.sin(th)
                for _ in range(2):  # fit, drop the points that stray (text and drawings crossing the line), fit again
                    fx, fy, fr = fit(x[ok], y[ok])
                    d = np.hypot(x - fx, y - fy) - fr
                    ok &= np.abs(d) < 2.5
                if ok.mean() > 0.35:
                    rings.append((fr, fx, fy, d[ok].std(), ok.mean()))
            if not rings:
                break
            cx, cy = np.mean([q[1] for q in rings]), np.mean([q[2] for q in rings])
        big = max(q[0] for q in rings)
        for k, (fr, fx, fy, sd, share) in enumerate(sorted(rings, reverse=True), 1):
            rows.append((p, k, round(fr * Q), f"{100 * share:.0f}", f"{100 * np.hypot(fx - cx, fy - cy) / big:.2f}", f"{100 * sd / fr:.2f}"))
            print(*rows[-1], sep="\t")
    (ROOT / "meaning/circle-centers.tsv").write_text("# written by tools/circle-centers.py\n" + "\n".join("\t".join(map(str, q)) for q in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
