"""The fix tried: take out of the written surfaces the grid cells that contradict the ray order (rays.py).

    python dev/projD/drop_flagged.py S Z OUT

Writes a copy of $S/p4/outZ to OUT with those cells set to -1. No reference is used. Development heights only.
Score with bench/surfaces.py, unchanged."""

import os
import shutil
import sys
import numpy as np
import tifffile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..', 'bench'), os.path.join(HERE, '..', '..'), HERE]
import points  # noqa: E402
import rays  # noqa: E402


def main():
    S, z, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    s = points.scroll(S, z)
    G = list(points.grids('foliation', f'{S}/p4/out{z}', s))
    F = rays.flags(s, G)
    shutil.copytree(f'{S}/p4/out{z}', out)
    dropped = total = 0
    for (g, v, step, info, extra), flag in zip(G, F):
        d = f'{out}/{info["name"]}'
        xyz = {c: tifffile.imread(f'{d}/{c}.tif') for c in 'xyz'}
        ok = (xyz['x'] > 0) & (xyz['y'] > 0) & (xyz['z'] > 0)
        # the same crop as points.grids: the grid cells that reach the region
        local = xyz['z'].astype(np.float64) - s.origin[0]
        k = ok & (local > -40) & (local < s.shape[0] + 40)
        r, c = np.nonzero(k.any(1))[0], np.nonzero(k.any(0))[0]
        r, c = slice(max(r[0] - 1, 0), r[-1] + 2), slice(max(c[0] - 1, 0), c[-1] + 2)
        full = np.zeros(ok.shape, bool)
        full[r, c] = flag
        full &= ok
        dropped += full.sum()
        total += ok.sum()
        for name, a in xyz.items():
            a[full] = -1
            tifffile.imwrite(f'{d}/{name}.tif', a, compression='zlib')
    print(f'z {z}: {dropped} of {total} grid points dropped ({100 * dropped / total:.2f}%)')


if __name__ == '__main__':
    main()
