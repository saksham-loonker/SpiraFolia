"""Do the surfaces of Scroll 1 stay in the written layer? Judged with the scroll team's published ink predictions.

    python bench/ink.py ROOT OUT        after `bench/winding.py PHercParis4 ROOT WORK`; OUT is the --out of foliation-scroll

Both the exported surfaces and the team's whole-scroll fit (generation 19) are sampled in the published 3D ink predictions, in
bands of the fit's own wrap labels (for the exported surfaces: the label of the nearest fit point within 40 voxels).
contrast: mean ink at offsets of -12..12 voxels along the normal, (max - min) / mean. Ink lies in one layer of the papyrus, so
a surface that stays in that layer has a peak, and one that cuts through layers is flat. Also at matched places only: cells of
32 voxels in which both surfaces exist, with equal weight; 95% interval of the difference by resampling blocks of 256 voxels.
size: strongest ink within 3 (or 8) voxels, threshold 128, area-weighted median area (mm2) of the connected pieces. `null` is the
same for the surfaces moved outwards by 6 voxels. This says nothing about wrap numbers and reads no text."""

import argparse
import glob
import json
import os
import sys
from multiprocessing import Pool
import numpy as np
import tifffile
from scipy.ndimage import label, map_coordinates
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from foliation import io  # noqa: E402
from foliation.render import upsample  # noqa: E402

INK = 'https://vesuvius-challenge-open-data.s3.amazonaws.com/PHercParis4/representations/predictions/ink-3d/'
MODELS = {  # name: path, level at 19.2 um
    'fullsup': (INK + '20260411134726-ink3d-20260428123845-v3-78k-fullsup.zarr', '3'),
    'student': (INK + '20260411134726-ink3d-20260926084000-student-v12A-25000-c7766be9-L1.zarr', '2'),
}
ORIGIN, SHAPE = np.array([8320, 1216, 1792]), np.array([768, 4928, 5760])
BANDS = [(30, 44), (60, 74), (75, 89), (90, 104), (105, 119)]
VOXEL = 9.6e-3  # mm
OFFSETS = np.arange(-12, 13)
CENTRE, SHIFT = -1, 6  # where both surfaces peak in the control band 30-44; the null
CELL, BLOCK = 32, 8


def volume(root, name):
    f = os.path.join(root, 'paris4', f'ink_{name}.npy')
    if not os.path.exists(f):
        v, lo, n = io.Volume(*MODELS[name]), ORIGIN // 2, SHAPE // 2
        a = np.lib.format.open_memmap(f + '.part', 'w+', np.uint8, tuple(int(i) for i in n))
        for z in range(0, n[0], 128):
            h = min(z + 128, n[0])
            a[z:h] = v.read(lo + [z, 0, 0], lo + [h, n[1], n[2]])
        a.flush()
        os.replace(f + '.part', f)
    return f


def band(w):
    b = np.full(w.shape, -1, np.int8)
    for i, (lo, hi) in enumerate(BANDS):
        b[(w >= lo) & (w <= hi)] = i
    return b


def surfaces(root, out):
    z, y, x, w = (tifffile.imread(os.path.join(root, 'paris4', n + '.tif')) for n in ('z', 'y', 'x', 'windings'))
    r = np.nonzero(((z > ORIGIN[0]) & (z < ORIGIN[0] + SHAPE[0])).any(1))[0]
    r = slice(r[0], r[-1] + 1)
    g, w = np.stack([z[r], y[r], x[r]], -1).astype(np.float32), w[r]
    g[(g[..., 0] < ORIGIN[0] + 2) | (g[..., 0] > ORIGIN[0] + SHAPE[0] - 2) | (w == -1)] = -1
    ok = g[..., 0] >= 0
    tree, names, jobs = cKDTree(g[ok]), w[ok], []
    for n in [n for lo, hi in BANDS for n in range(lo, hi + 1)]:
        c = np.nonzero(((w == n) & ok).any(0))[0]
        s = slice(c[0], c[-1] + 2)
        q = g[:, s].copy()
        q[(w[:, s] != n) & (w[:, s] != n + 1)] = -1
        jobs.append(('fit', q, np.where(w[:, s] == n, band(w[:, s]), -1)))
    for p in sorted(glob.glob(os.path.join(out, 'w*'))):
        q = io.read_tifxyz(p)[0].astype(np.float32)
        v = q[..., 0] >= 0
        d, j = tree.query(q[v], distance_upper_bound=40)
        near, b, r = np.isfinite(d), np.full(v.shape, -1, np.int8), np.full(len(d), -1, np.int8)
        r[near] = band(names[j[near]])
        b[v] = r
        if (b >= 0).sum() > 30:
            jobs.append(('foliation', q, b))
    return jobs


def layers(q, b, k):
    """Refined nodes: mask, band, area (mm2), position in the region, outward normal."""
    G, ok = upsample(q, k)
    b = np.repeat(np.repeat(b, k, 0), k, 1)[: ok.shape[0], : ok.shape[1]]
    N = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))
    A = np.linalg.norm(N, axis=-1)
    unit = (20 / k) ** 2
    ok = ok & (b >= 0) & (A > unit / 4) & (A < 3 * unit)
    P, N = G[ok] - ORIGIN, N[ok] / A[ok][:, None]
    N *= np.sign(np.einsum('ij,ij->i', N[:, 1:], AXIS.offset(P)))[:, None]
    return ok, b, A * VOXEL**2, P, N


def ink(v, P, N, o):
    return map_coordinates(v, ((P + o * N - 0.5) / 2).T, order=1, output=np.float32)


def contrast(job):
    who, q, b = job
    ok, b, A, P, N = layers(q, b, 2)
    if ok.sum() < 20:
        return None
    n = SHAPE // CELL + 1
    c = np.clip(P // CELL, 0, n - 1).astype(np.int64)
    cell, of = np.unique(((c[:, 0] * n[1] + c[:, 1]) * n[2] + c[:, 2]) * len(BANDS) + b[ok], return_inverse=True)
    I = [[np.bincount(of, A[ok] * ink(v, P, N, o), len(cell)) for o in OFFSETS] for v in VOLUMES]
    return who, cell, np.bincount(of, A[ok], len(cell)), np.array(I).transpose(2, 0, 1)


def size(job):
    who, q, b = job
    ok, b, A, P, N = layers(q, b, 10)
    if ok.sum() < 500:
        return None
    out, r = {}, range(CENTRE - 8, CENTRE + SHIFT + 9)
    I = np.stack([map_coordinates(VOLUMES[0], ((P + o * N - 0.5) / 2).T, order=1, output=np.uint8) for o in r])
    for tag, c in (('', CENTRE), ('_null', CENTRE + SHIFT)):
        for h in (3, 8):
            v = np.zeros(ok.shape, np.uint8)
            v[ok] = I[c - h - r[0] : c + h + 1 - r[0]].max(0)
            L, n = label(v >= 128, np.ones((3, 3)))
            area = np.bincount(L.ravel(), np.where(ok, A, 0).ravel(), n + 1)[1:]
            first = np.zeros(n + 1, int)
            first[L[ok]] = b[ok]
            out[f'size{h}{tag}'] = [area[first[1:] == i] for i in range(len(BANDS))]
    return who, out


def depth(I, w):
    p = (I * w[:, None, None]).sum(0) / w.sum()
    return (p.max(1) - p.min(1)) / p.mean(1)


def collect(R, who):
    R = [r for r in R if r and r[0] == who]
    cell, of = np.unique(np.concatenate([r[1] for r in R]), return_inverse=True)
    w = np.bincount(of, np.concatenate([r[2] for r in R]))
    I = np.zeros((len(cell), len(VOLUMES), len(OFFSETS)))
    np.add.at(I, of, np.concatenate([r[3] for r in R]))
    return cell, w, I / w[:, None, None]


def main():
    global VOLUMES, AXIS
    a = argparse.ArgumentParser(description='Ink on the surfaces of Scroll 1.')
    a.add_argument('root')
    a.add_argument('out')
    a = a.parse_args()
    VOLUMES = [np.load(volume(a.root, m), mmap_mode='r') for m in MODELS]
    AXIS = Axis(os.path.join(a.root, 'paris4', 'umbilicus.json'))
    jobs, res = surfaces(a.root, a.out), {}
    with Pool(4) as pool:
        R = pool.map(contrast, jobs, chunksize=2)
        print('contrast done', flush=True)
        Z = pool.map(size, jobs, chunksize=2)
    T = {who: collect(R, who) for who in ('fit', 'foliation')}
    rng = np.random.default_rng(0)
    n = SHAPE // CELL + 1
    for i, (lo, hi) in enumerate(BANDS):
        r = res[f'{lo}-{hi}'] = {}
        for who, (cell, w, I) in T.items():
            k = cell % len(BANDS) == i
            r[who] = dict(area_cm2=w[k].sum() / 100, contrast=dict(zip(MODELS, depth(I[k], w[k]))))
            for name in ('size3', 'size3_null', 'size8', 'size8_null'):
                s = np.sort(np.concatenate([z[1][name][i] for z in Z if z and z[0] == who]))
                r[who][name] = s[np.searchsorted(np.cumsum(s), s.sum() / 2)]
        (cf, wf, If), (cm, wm, Im) = T['fit'], T['foliation']
        both, jf, jm = np.intersect1d(cf, cm, return_indices=True)
        k = both % len(BANDS) == i
        c, jf, jm = both[k] // len(BANDS), jf[k], jm[k]
        w = np.minimum(wf[jf], wm[jm])
        z, y, x = c // (n[1] * n[2]), c // n[2] % n[1], c % n[2]
        block = np.unique((z // BLOCK * 1000 + y // BLOCK) * 1000 + x // BLOCK, return_inverse=True)[1]
        d = []
        for _ in range(500):
            t = w * np.bincount(rng.integers(0, block.max() + 1, block.max() + 1), minlength=block.max() + 1)[block]
            d.append(depth(Im[jm], t) - depth(If[jf], t))
        r['matched'] = dict(
            area_cm2=w.sum() / 100,
            blocks=int(block.max() + 1),
            fit=dict(zip(MODELS, depth(If[jf], w))),
            foliation=dict(zip(MODELS, depth(Im[jm], w))),
            difference_95=dict(zip(MODELS, np.percentile(d, [2.5, 97.5], axis=0).T.tolist())),
        )
        print(f'{lo}-{hi}', json.dumps(r, default=float), flush=True)
    res = json.loads(json.dumps(res, default=float), parse_float=lambda v: round(float(v), 4))
    json.dump(res, open(os.path.join(HERE, 'ink_PHercParis4.json'), 'w'), indent=1)


class Axis:
    def __init__(s, path):
        s.at = io.load_umbilicus(path)

    def offset(s, P):
        return P[:, 1:] + ORIGIN[1:] - s.at(P[:, 0] + ORIGIN[0])[:, 1:]


if __name__ == '__main__':
    main()
