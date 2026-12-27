"""Downloads of the development heights: convert a stored raw-margin run of foliation-confidence to the published form.

    python dev/dev_heights_confidence.py CONF DEST

CONF: a set written by foliation-confidence before the density was adopted (confidence.tif = raw margin of the part
or piece, part.tif, confidence_parts.npz, turns.json with 'confidence' = raw piece margin). DEST: a full copy in which
confidence.tif is the margin divided by the ridge points of the part (part.tif >= 0) or piece, turns.json has
'margin' = the raw piece margin and 'confidence' = margin / piece ridge points, and the top-level 'confidence' entry is
that of the program. This is the formula of foliation/confidence.py, applied to the stored values (float32 margins, so
results may differ from a fresh run in the last bit). No wrap number or surface changes.
"""
import json
import os
import shutil
import sys

import numpy as np
import tifffile

conf, dest = sys.argv[1:3]
z = np.load(os.path.join(conf, 'confidence_parts.npz'))
names = [str(n) for n in z['names']]
pp, ptp = z['piece_points'], z['part_points']
rows = json.load(open(os.path.join(conf, 'turns.json')))
by = {r['name']: r for r in rows['pieces']}
shutil.copytree(conf, dest, ignore=shutil.ignore_patterns('confidence.tif', 'turns.json'))
for i, n in enumerate(names):
    src, d = os.path.join(conf, n), os.path.join(dest, n)
    c = tifffile.imread(os.path.join(src, 'confidence.tif')).astype(np.float64)
    part = tifffile.imread(os.path.join(src, 'part.tif'))
    pts = np.where(part >= 0, ptp[np.maximum(part, 0)], pp[i])
    out = np.where(c >= 0, c / np.maximum(pts, 1), -1).astype(np.float32)
    tifffile.imwrite(os.path.join(d, 'confidence.tif'), out, compression='zlib')
    r = by.get(n)
    if r is not None and r.get('confidence') is not None:
        r['margin'] = r['confidence']
        r['confidence'] = r['margin'] / max(pp[i], 1)
rows['confidence'] = dict(
    unit='weight of one firm contact per ridge point',
    piece='least extra energy if the piece moved by one wrap against all other written pieces (margin, exact), divided by its ridge points',
    vertex='confidence.tif: the same for the part of the piece on the sheet under the vertex, or the whole piece where that part is small',
    tested='higher confidence, more points right on the hand-made segments of Scroll 1: area under the curve 0.73 / 0.67 per vertex at z 8320 / 9984',
    unverified='not the largest piece of its turn; on the hand-made segments of Scroll 1 at z 8320 and 9984 such pieces were right '
    'at 92.5% and 68.1% of their points, the largest pieces at 97.4% and 90.5%',
)
json.dump(rows, open(os.path.join(dest, 'turns.json'), 'w'), indent=1)
print('written', dest, len(names))
