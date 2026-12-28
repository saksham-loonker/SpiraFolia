"""hash.py DIR N : sha256 of every array of layersNNN.npz of N slabs, one line each (to compare without keeping both sets)."""
import sys, hashlib, numpy as np
d, n = sys.argv[1], int(sys.argv[2])
for k in range(n):
    z = np.load(f'{d}/layers{k:03d}.npz')
    for f in sorted(z.files):
        a = z[f]
        print(k, f, a.dtype, a.shape, hashlib.sha256(a.tobytes()).hexdigest())
