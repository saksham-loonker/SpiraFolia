"""foliation-render SURFACE VOLUME OUT.png: sample the CT along a tifxyz surface (mean over a few layers around it)."""

import argparse
import numpy as np
from scipy.ndimage import map_coordinates
from . import io


def upsample(g, k):
    """Bilinear refinement of a (rows, cols, zyx) grid by an integer factor; cells with a missing corner stay missing."""
    ok = g[..., 0] >= 0
    h, w = (g.shape[0] - 1) * k + 1, (g.shape[1] - 1) * k + 1
    r, c = np.meshgrid(np.arange(h) / k, np.arange(w) / k, indexing='ij')
    r0 = np.minimum(r.astype(int), g.shape[0] - 2)
    c0 = np.minimum(c.astype(int), g.shape[1] - 2)
    a = (r - r0)[..., None]
    b = (c - c0)[..., None]
    f = lambda i, j: g[r0 + i, c0 + j].astype(np.float64)
    G = (1 - a) * ((1 - b) * f(0, 0) + b * f(0, 1)) + a * ((1 - b) * f(1, 0) + b * f(1, 1))
    return G, ok[r0, c0] & ok[r0 + 1, c0] & ok[r0, c0 + 1] & ok[r0 + 1, c0 + 1]


def _block(g, step, read, layers, reduce):
    G, ok = upsample(g, max(int(round(step)), 1))
    out = np.zeros(ok.shape, np.float32)
    if not ok.any():
        return out, ok
    n = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    p = G[ok]
    n = n[ok]
    lo = np.floor(p.min(0)).astype(int) - 8
    hi = np.ceil(p.max(0)).astype(int) + 9
    v = read(lo, hi).astype(np.float32)
    s = np.stack([map_coordinates(v, (p + t * n - lo).T, order=1) for t in layers])
    out[ok] = s.max(0) if reduce == 'max' else s.mean(0)
    return out, ok


def render(g, step, read, layers=range(-3, 4), reduce='mean', columns=64):
    """One pixel per voxel, computed a few columns of the grid at a time. read(lo, hi) -> CT box."""
    k = max(int(round(step)), 1)
    w = g.shape[1] - 1
    out = []
    for c in range(0, w, columns):
        a, b = max(c - 1, 0), min(c + columns + 1, w)
        i, m = _block(g[:, a : b + 1], step, read, layers, reduce)
        e = (c - a) * k
        n = (min(c + columns, w) - c) * k + (c + columns >= w)
        out.append((i[:, e : e + n], m[:, e : e + n]))
    return tuple(np.concatenate([o[q] for o in out], 1) for q in range(2))


def main(argv=None):
    p = argparse.ArgumentParser(prog='foliation-render', description=__doc__)
    p.add_argument('surface')
    p.add_argument('volume')
    p.add_argument('out')
    p.add_argument(
        '--layers', type=int, nargs=2, default=(-3, 3), help='first and last offset along the normal, in voxels'
    )
    p.add_argument('--max', action='store_true', help='maximum instead of mean')
    p.add_argument('--level', default='0')
    a = p.parse_args(argv)
    g, meta = io.read_tifxyz(a.surface)
    img, ok = render(
        g,
        1 / meta['scale'][0],
        io.Volume(a.volume, a.level).read,
        range(a.layers[0], a.layers[1] + 1),
        'max' if a.max else 'mean',
    )
    lo, hi = np.percentile(img[ok], [0.5, 99.5])
    from PIL import Image

    Image.fromarray((np.clip((img - lo) / (hi - lo + 1e-9), 0, 1) * 255 * ok).astype(np.uint8)).save(a.out)
    print(a.out, img.shape)


if __name__ == '__main__':
    main()
