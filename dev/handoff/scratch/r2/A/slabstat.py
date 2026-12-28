"""slabstat.py WORK n k... : patches, raw relations and groups of single slabs (frozen code)."""
import sys, numpy as np
sys.path.insert(0, '/home/user/vesuviusmesh')
from foliation.scroll import Joint
w = sys.argv[1]
for k in map(int, sys.argv[2:]):
    r = dict(np.load(f'{w}/relations{k:03d}.npz')); p = dict(np.load(f'{w}/patches{k:03d}.npz'))
    J = Joint((k,), lambda _: r, lambda _: p, (96, 48, 24, 16))
    print(f'slab {k:2d}: {len(p["cnt"]):8d} patches, mean points {p["cnt"].mean():5.1f}, raw cont {len(r["cw"]):9d} (cw>0.3: {(r["cw"]>0.3).mean():.2f}) stack {len(r["sw"]):9d}; alone {J.n:7d} groups, {len(J.cont[0])+len(J.stack[0]):8d} merged relations', flush=True)
