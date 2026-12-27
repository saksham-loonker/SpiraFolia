"""compare.py DIR1 DIR2 N : are the layers of N slabs identical, array for array?"""
import sys, numpy as np
a, b, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
bad, patches = [], 0
for k in range(n):
    p, q = np.load(f'{a}/layers{k:03d}.npz'), np.load(f'{b}/layers{k:03d}.npz')
    assert sorted(p.files) == sorted(q.files)
    for f in p.files:
        u, v = p[f], q[f]
        if u.dtype != v.dtype or u.shape != v.shape or not np.array_equal(u, v):
            bad.append((k, f))
    patches += len(p['x'])
print(f'{n} slabs, {patches} patches, arrays {p.files}: ' + ('IDENTICAL' if not bad else f'DIFFERENT {bad}'))
print('certified optimal:', bool(np.load(f'{a}/layers000.npz')['optimal']), bool(np.load(f'{b}/layers000.npz')['optimal']))
