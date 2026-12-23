"""Compare greens across the fold of plant sheets. Run with --table to publish the measurements."""
import argparse
import csv
import itertools
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def read_rows(name):
    with (ROOT / 'pages' / name).open(encoding='utf-8') as f:
        yield from csv.DictReader((line for line in f if not line.startswith('#')), delimiter='\t')


def measure(image, margin=12):
    red, green, blue = image.transpose(2, 0, 1)
    mask = ((green - red >= margin) & (green - blue >= margin)
            & (green >= 55) & (green <= 190))
    if mask.sum() >= 600:
        return np.median(image[mask], axis=0)


def samples():
    scans = {r['folio']: r for r in read_rows('pages.tsv')}
    sheets = defaultdict(list)
    for row in read_rows('holdout.tsv'):
        if row['set'] == 'development' and row['section'] == 'H' and row['sheet'][0] in 'ABCDEFG':
            sheets[row['sheet']].append(row)
    for sheet, rows in sorted(sheets.items()):
        if len(rows) != 4:
            continue
        assert [r['page'][-1] for r in rows] == list('rvrv')
        assert len({r['hand'] for r in rows}) == 1
        pages = []
        for row in rows:
            scan = scans[row['page']]
            image = cv2.imread(str(ROOT / scan['file']), cv2.IMREAD_REDUCED_COLOR_4)
            h, w = image.shape[:2]
            image = cv2.resize(image, (int(720*w/h), 720), interpolation=cv2.INTER_AREA)
            rgb = image[40:680, 56:-56, ::-1].astype(float)
            light = np.percentile(rgb, 90, axis=(0, 1))
            pages.append(dict(page=row['page'], image=scan['image'], green=measure(rgb),
                              light=light, adjusted=measure(rgb / light * [220, 200, 180]),
                              loose=measure(rgb, 6), strict=measure(rgb, 18)))
        yield sheet, rows[0]['hand'], pages


def compare(sheets, key, by_scribe=False):
    groups = defaultdict(list)
    for sheet, hand, pages in sheets:
        if all(p[key] is not None for p in pages):
            groups[sheet[0], hand if by_scribe else None].append([p[key] for p in pages])
    totals = np.zeros(1)
    count = 0
    closest = 0
    expected = 0
    for group in groups.values():
        n = len(group)
        if n < 2:
            continue
        count += n
        # Keep front and back together. Pair first halves with every order of second halves.
        a = np.array(group)
        differences = a[:, None, :2, None, :] - a[None, :, None, 2:, :]
        distances = np.linalg.norm(differences, axis=-1).mean(axis=(2, 3))
        closest += np.count_nonzero(distances.argmin(axis=1) == np.arange(n))
        expected += 1
        scores = [distances[range(n), order].sum() for order in itertools.permutations(range(n))]
        totals = np.add.outer(totals, scores).ravel()
    if key == 'green' and not by_scribe:
        print('Closest second half correct', closest, 'of', count, 'expected', expected)
    print(key, 'same scribe' if by_scribe else 'all scribes', count, 'sheets',
          'actual', round(totals[0]/count, 3), 'average', round(totals.mean()/count, 3),
          'as close or closer', np.count_nonzero(totals <= totals[0] + 1e-8), 'of', len(totals))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--table', action='store_true')
    args = parser.parse_args()
    sheets = list(samples())
    primary = [s for s in sheets if all(p['green'] is not None for p in s[2])]
    print('Included', [s[0] for s in primary])
    for key in ('green', 'light', 'adjusted'):
        for by_scribe in (False, True):
            compare(primary, key, by_scribe)
    for key in ('loose', 'strict'):
        compare(sheets, key)
    same = []
    for _, _, pages in primary:
        a, b, c, d = (p['green'] for p in pages)
        same.append(np.linalg.norm(a-d) + np.linalg.norm(b-c)
                    < np.linalg.norm(a-c) + np.linalg.norm(b-d))
    print('Closer on the same face', sum(same), 'of', len(same))
    if args.table:
        with (ROOT / 'web/site/data/plant-greens.tsv').open('w', newline='', encoding='utf-8') as f:
            out = csv.writer(f, delimiter='\t', lineterminator='\n')
            out.writerow(['Bundle', 'Sheet', 'Scribe', 'Page', 'Red', 'Green', 'Blue', 'Yale photo'])
            for sheet, hand, pages in primary:
                for p in pages:
                    out.writerow([sheet[0], sheet, hand, p['page'], *p['green'], p['image']])


if __name__ == '__main__':
    main()
