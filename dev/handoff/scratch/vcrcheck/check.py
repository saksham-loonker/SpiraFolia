"""check.py FOLDER... : load every tifxyz with the team's vc_reader and compare with the raw tif files"""
import sys, json, glob, os
import numpy as np, tifffile
from vc_reader import tifxyz
print([n for n in dir(tifxyz) if not n.startswith('_')])
n = bad = 0; rows = []
for root in sys.argv[1:]:
    for d in sorted(glob.glob(os.path.join(root, 'w*_*'))):
        s = tifxyz.read(d, mask=False)
        xyz, valid = np.asarray(s.xyz), np.asarray(s.valid)
        raw = np.stack([tifffile.imread(f'{d}/{c}.tif') for c in 'xyz'], -1)
        ok = raw[..., 2] > 0
        same = valid.shape == ok.shape and (valid == ok).all() and np.allclose(xyz[valid], raw[ok])
        n += 1; bad += not same
        rows.append((d, xyz.shape, int(valid.sum()), same))
print('surfaces', n, 'read back differently', bad)
print(rows[0], rows[-1])
m = tifxyz.read_metadata(rows[0][0]) if hasattr(tifxyz, 'read_metadata') else None
print('metadata', m, [a for a in dir(m) if not a.startswith('_')])
