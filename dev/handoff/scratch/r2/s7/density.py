"""Pre-declared density test (protocol log, 2026-12-27 14:05 UTC): margin / ridge points of the set the cut moves.

    python density.py CONF DEST     CONF holds the output of foliation-confidence (confidence.tif, part.tif,
                                    turns.json, confidence_parts.npz); DEST gets a copy whose confidence is the density
"""
import json
import os
import sys

import numpy as np
import tifffile

conf, dest = sys.argv[1:3]
z = np.load(os.path.join(conf, 'confidence_parts.npz'))
names = [str(n) for n in z['names']]
pp, ptp = z['piece_points'], z['part_points']
rows = json.load(open(os.path.join(conf, 'turns.json')))
os.makedirs(dest, exist_ok=True)
by = {r['name']: r for r in rows['pieces']}
for i, n in enumerate(names):
    src, d = os.path.join(conf, n), os.path.join(dest, n)
    os.makedirs(d, exist_ok=True)
    for f in ('x.tif', 'y.tif', 'z.tif', 'meta.json'):
        if not os.path.exists(os.path.join(d, f)):
            os.symlink(os.path.join(src, f), os.path.join(d, f))
    c = tifffile.imread(os.path.join(src, 'confidence.tif')).astype(np.float64)
    part = tifffile.imread(os.path.join(src, 'part.tif'))
    pts = np.where(part >= 0, ptp[np.maximum(part, 0)], pp[i])
    out = np.where(c >= 0, c / np.maximum(pts, 1), -1).astype(np.float32)
    tifffile.imwrite(os.path.join(d, 'confidence.tif'), out)
    if n in by and by[n].get('confidence') is not None:
        by[n]['confidence'] = by[n]['confidence'] / max(pp[i], 1)
json.dump(rows, open(os.path.join(dest, 'turns.json'), 'w'))
print('written', dest, len(names))
