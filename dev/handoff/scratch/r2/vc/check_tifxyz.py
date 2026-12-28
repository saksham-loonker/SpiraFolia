import sys, glob, os
import numpy as np, tifffile
from vc_reader import tifxyz
n = bad = 0
for d in sorted(glob.glob(os.path.join(sys.argv[1], 'w*_*'))):
    s = tifxyz.read(d, mask=False)
    xyz, valid = np.asarray(s.xyz), np.asarray(s.valid)
    raw = np.stack([tifffile.imread(f'{d}/{c}.tif') for c in 'xyz'], -1)
    ok = raw[..., 2] > 0
    n += 1
    bad += not (valid.shape == ok.shape and (valid == ok).all() and np.allclose(xyz[valid], raw[ok]))
    tifxyz.read_metadata(d)
print('surfaces', n, 'read back differently', bad)
