"""How good are the wrap numbers where a hand-made segment demonstrably lies on papyrus?

    python bench/papyrus.py ROOT WORK [WORK ...]       after bench/winding.py PHercParis4 ROOT WORK; downloads about 2 GB more

Some of the 25 hand-made segments of Scroll 1 run across the sheets in places, so there is no right answer there. Every segment is
cut into tiles of 24 x 24 points about 8 voxels apart, and up to 90 of them are drawn at random. Along the segment's own normal,
the published recto prediction (2.4 um, 20260413141734) is sampled from 14 voxels below to 14 above. A tile lies on papyrus if
the share of points on the prediction, best within 2 voxels of the segment, exceeds the lowest one along the normal by 0.4.
Neither the solver nor the fit plays any part in that. Note that a run with --second uses the recto prediction itself, where the
first one has nothing.

Scores: `exact` and `within_one` as in winding.py, one offset per segment (the most common one), on papyrus and elsewhere. Tiles
stand for all tiles of their segment. `pairs`: two points of one segment, both on papyrus; is the difference of their wrap
numbers right? This needs no offset, and a single slip does not spoil a whole segment. The team's fit is scored on the same points."""

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import tifffile
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winding as w  # noqa: E402
from foliation import io  # noqa: E402
from foliation.scroll import Scroll  # noqa: E402

RECTO = (
    w.DATA
    + 'representations/predictions/surfaces/20260411134726-surface-20260413141734-surface-recto-2um-ps256-L0-th0.45.zarr'
)
SIDE, MOST, CLEAR = 24, 90, 0.4
DEPTH = np.arange(-14, 15, 2.0)
KINDS = {  # distance in voxels, wraps apart
    'same wrap, 30 to 100': (30, 100, 0, 0.4),
    'same wrap, 100 to 300': (100, 300, 0, 0.4),
    'same wrap, 300 to 1000': (300, 1000, 0, 0.4),
    'next wrap, below 100': (0, 100, 0.6, 1.4),
    'two or three wraps, below 150': (0, 150, 1.6, 3.4),
}


def segment(folder, h, s):
    """Points about 8 voxels apart as a grid, with their normals and winding."""
    A = np.stack([tifffile.imread(f'{folder}/{h}/{n}.tif') for n in 'zyx'], -1).astype(float)
    ok = (A > 0).all(-1)
    step = np.median(np.linalg.norm(np.diff(A, axis=1), axis=-1)[ok[:, 1:] & ok[:, :-1]] / 4)
    k = max(1, int(round(8 / step)))
    A, ok = A[::k, ::k] / 4 - s.origin, ok[::k, ::k]
    ok &= ((A >= 0) & (A < s.shape)).all(-1)
    if ok.sum() < 200:
        return None
    N = np.cross(np.gradient(A, axis=0), np.gradient(A, axis=1))
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    v = np.full(ok.shape, np.nan)
    v[ok] = w.walk(s.axis.turn(A[ok]), ok)
    inner = np.zeros_like(ok)
    inner[1:-1, 1:-1] = ok[1:-1, 1:-1] & ok[:-2, 1:-1] & ok[2:, 1:-1] & ok[1:-1, :-2] & ok[1:-1, 2:]
    return A, N, v, inner


def tiles(folder, s):
    """Points, winding, segment, tile and weight of every point; contrast of every tile."""
    f = f'{folder}/tiles_{"_".join(str(int(v)) for v in (*s.origin, *s.shape))}.npz'
    if os.path.exists(f):
        t = dict(np.load(f))
        return dict(t, v=t['v'] * s.axis.hand)  # stored for hand = 1
    J = []
    for h, name in enumerate(w.HAND):
        g = segment(folder, name, s)
        if g is None:
            continue
        A, N, v, inner = g
        one = []
        for i in range(0, A.shape[0], SIDE):
            for j in range(0, A.shape[1], SIDE):
                q = (slice(i, i + SIDE), slice(j, j + SIDE))
                if inner[q].sum() > 150:
                    one.append((h, A[q][inner[q]], N[q][inner[q]], v[q][inner[q]]))
        n = len(one)
        if n > MOST:
            one = [one[k] for k in np.random.default_rng(0).choice(n, MOST, False)]
        J += [(*t, n / len(one)) for t in one]
    V, size = io.Volume(RECTO, '2'), np.array(s.shape)

    def profile(t):
        P, N = t[1:3]
        lo = np.maximum(np.floor(P.min(0) - 16), 0).astype(int)
        hi = np.minimum(np.ceil(P.max(0) + 17), size).astype(int)
        B = V.read(lo + s.origin, hi + s.origin) > 0
        at = lambda d: B[tuple(np.clip(np.rint(P + d * N - lo).astype(int), 0, hi - lo - 1).T)].mean()
        return [at(d) for d in DEPTH]

    with ThreadPoolExecutor(12) as ex:
        X = np.array(list(ex.map(profile, J)))
    n = [len(t[1]) for t in J]
    out = dict(
        P=np.concatenate([t[1] for t in J]),
        v=np.concatenate([t[3] for t in J]) * s.axis.hand,
        h=np.repeat([t[0] for t in J], n),
        tile=np.repeat(np.arange(len(J)), n),
        weight=np.repeat([t[4] for t in J], n),
        contrast=X[:, np.abs(DEPTH) <= 2].max(1) - X.min(1),
    )
    np.savez_compressed(f + '.part.npz', **out)
    os.replace(f + '.part.npz', f)
    return tiles(folder, s)


def shares(t, on, W, near):
    out = {}
    for name, k in (('on_papyrus', on), ('elsewhere', ~on)):
        a, each = np.zeros(4), {}
        for h in np.unique(t['h']):
            here = k & (t['h'] == h) & np.isfinite(t['v'])
            g = here & near
            a[3] += t['weight'][here].sum()
            if g.sum() < 300:
                continue
            d = np.rint(W[g] - t['v'][g]).astype(int)
            u, c = np.unique(d, return_counts=True)
            d, m = np.abs(d - u[c.argmax()]), t['weight'][g]
            a[:3] += m[d == 0].sum(), m[d <= 1].sum(), m.sum()
            each[w.HAND[h]] = float((d == 0).mean())
        out[name] = dict(exact=a[0] / a[2], within_one=a[1] / a[2], scored=a[2] / a[3], each=each)
    return out


def pairs(t, on, W, near, n=4000000):
    k = on & np.isfinite(t['v'])
    P, h, v = t['P'][k], t['h'][k], t['v'][k]
    e = np.where(near, np.rint(W - np.nan_to_num(t['v'])), np.nan)[k]
    r = np.random.default_rng(0)
    tree, A, B = cKDTree(np.c_[P, h * 1e5]), [], []
    for d in (40, 150, 400):  # partners at typical distances, then partners anywhere on the segment
        i = r.choice(len(P), min(60000, len(P)), False)
        g, j = tree.query(
            np.c_[P[i] + r.normal(size=(len(i), 3)) * d / 1.7, h[i] * 1e5], distance_upper_bound=30, workers=-1
        )
        A.append(i[np.isfinite(g)])
        B.append(j[np.isfinite(g)])
    c, o = np.bincount(h), np.argsort(h, kind='stable')
    i = r.integers(len(P), size=n)
    A.append(i)
    B.append(o[((np.cumsum(c) - c)[h[i]] + r.random(n) * c[h[i]]).astype(int)])
    A, B = np.concatenate(A), np.concatenate(B)
    d, dv = np.linalg.norm(P[A] - P[B], axis=1), np.abs(v[A] - v[B])
    both = np.isfinite(e[A]) & np.isfinite(e[B])
    out = {}
    for name, (a, b, lo, hi) in KINDS.items():
        g = both & (d > a) & (d < b) & (dv >= lo) & (dv < hi)
        out[name] = dict(right=float((e[A[g]] == e[B[g]]).mean()), pairs=int(g.sum()))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('root')
    p.add_argument('work', nargs='+')
    p.add_argument('--umbilicus', help='default: the published axis in ROOT')
    a = p.parse_args()
    folder = f'{a.root}/paris4'
    axis = io.load_umbilicus(a.umbilicus or f'{folder}/umbilicus.json')
    fit = None
    for d in a.work:
        with open(f'{d}/region.json') as f:
            m = json.load(f)
        s = Scroll(m['path'], m['origin'], m['shape'], axis, d, m['level'], second=m.get('second'), log=None)
        t = tiles(folder, s)
        on = t['contrast'][t['tile']] > CLEAR
        if fit is None:
            P, V, _ = w.fit(folder, s)
            W, _, near = w.nearest(P, V, s)(t['P'])
            fit = dict(**shares(t, on, W, near), pairs=pairs(t, on, W, near))
        W, _, near = w.Solved(s)(t['P'])
        r = dict(
            share_on_papyrus=float(np.average(on, weights=t['weight'])),
            segments_on_papyrus={w.HAND[h]: float(on[t['h'] == h].mean()) for h in np.unique(t['h'])},
            solver=dict(**shares(t, on, W, near), pairs=pairs(t, on, W, near)),
            fit=fit,
        )
        with open(f'{d}/papyrus.json', 'w') as f:
            json.dump(r, f, indent=1)
        print(f'{d}: {100 * r["share_on_papyrus"]:.0f}% of the segment points lie on papyrus')
        for name, q in (('solver', r['solver']), ('fit', fit)):
            for k in ('on_papyrus', 'elsewhere'):
                print(f'  {name:6} {k:10}', *(f'{e} {100 * q[k][e]:.1f}%' for e in ('exact', 'within_one', 'scored')))
            print(f'  {name:6} pairs     ', *(f'{k}: {100 * v["right"]:.1f}%;' for k, v in q['pairs'].items()))


if __name__ == '__main__':
    main()
