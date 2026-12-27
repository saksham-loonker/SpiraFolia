"""Written surfaces of any program, one per wrap, against the references of tests 1 and 2: the same points and rules for all.

    python bench/surfaces.py PHerc0139 ROOT WORK NAME=TOOL:FOLDER [...]
    python bench/surfaces.py PHercParis4 ROOT WORK NAME=TOOL:FOLDER [...]

WORK is a work directory of foliation-scroll; only its region.json is used (which box, which axis, which direction). FOLDER holds
tifxyz surfaces in voxels of the surface prediction. TOOL says how they are numbered:
  foliation   folders wNNN_R, turn in meta.json, cut where the angle is half a turn
  turncount   folders .._wNNN, turn in meta.json, cut where the angle is 0 (github.com/YKZidan/turncount)
  sheetwalk   folders wNNN, cut where the angle is 0, each running on a little (github.com/musicowololo-source/sheetwalk)
  voluta      folders PHerc0139_tNNN, turn in meta.json, winding turn + 1 - ((atan2(dy, dx) / 2 pi - 1/4) mod 1) as in its
              locate.py, that is a cut a quarter turn from foliation's (github.com/AndreasHad04/pherc139-unrolled)
A folder may be followed by @FILE, a 3 x 4 matrix (z y x, .json) that takes its points to voxels of the prediction.

A reference point counts as covered if a surface passes within 3 voxels, and as right if the nearest one has the right number:
`right` is a share of the covered points, `of_all` of all points. Every program gets the offsets that suit it best: one per
group of wraps for PHerc0139, one per hand-made segment for PHercParis4, both as in winding.py. On PHercParis4 the points are the
tiles of papyrus.py, so that they can be split into those on papyrus and the rest."""

import argparse
import glob
import json
import os
import re
import sys
import numpy as np
from scipy.ndimage import label
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import papyrus  # noqa: E402
import winding  # noqa: E402
from foliation import io, render  # noqa: E402
from foliation.scroll import Scroll  # noqa: E402

CUT = {'foliation': -0.5, 'turncount': 0.0, 'sheetwalk': 0.0, 'voluta': -0.25}
wrap = winding.wrap


def number(tool, folder, meta):
    if tool == 'foliation':
        return meta['foliation']['turn']
    return meta['turn'] if tool in ('turncount', 'voluta') else int(re.search(r'w(\d+)$', folder)[1])


def grids(tool, folder, s, to=None):
    """Grid in voxels of the region and winding of every point. Surface n covers the windings n + CUT to n + CUT + 1."""
    for d in sorted({os.path.dirname(f) for f in glob.glob(folder + '/**/x.tif', recursive=True)}):
        with open(d + '/meta.json') as f:
            meta = json.load(f)
        g = io.read_tifxyz(d)[0].astype(np.float64)
        ok = (g > 0).all(-1)
        if to is not None:
            g = g @ to[:, :3].T + to[:, 3]
        g = g - s.origin
        k = ok & (g[..., 0] > -40) & (g[..., 0] < s.shape[0] + 40)
        if not k.any():
            continue
        r, c = np.nonzero(k.any(1))[0], np.nonzero(k.any(0))[0]
        r, c = slice(max(r[0] - 1, 0), r[-1] + 2), slice(max(c[0] - 1, 0), c[-1] + 2)
        g, ok = g[r, c], k[r, c]
        if min(ok.shape) < 2:
            continue
        V = np.full(ok.shape, np.nan)
        part, m = label(ok)
        n = number(tool, d, meta) + CUT[tool] + 0.5
        for i in range(1, m + 1):
            q = part == i
            if q.sum() < 4:
                continue
            v = winding.walk(s.axis.turn(g[q]), q)
            V[q] = v + np.rint(np.median(n - v))
        g[~ok] = -1e4
        yield g, V, 1 / meta['scale'][0]


class Surfaces:
    """Winding of the nearest surface, as `Solved` in winding.py gives that of the nearest patch."""

    def __init__(s, scroll, tool, folder, to=None):
        s.s, s.G = scroll, list(grids(tool, folder, scroll, to))

    def __call__(s, P, near=3.0):
        W, ok = np.zeros(len(P)), np.zeros(len(P), bool)
        t = s.s.axis.turn(P)
        at = (P[:, 0] // 256).astype(int)
        for k in np.unique(at):
            m = np.nonzero(at == k)[0]
            rough = cKDTree(np.unique((P[m] // 16).astype(int), axis=0) * 16.0 + 8)
            Q, V = [], []
            for g, v, step in s.G:
                r = np.nonzero(((g[..., 0] >= 256 * k - 30) & (g[..., 0] <= 256 * k + 286)).any(1))[0]
                if len(r) < 2:
                    continue
                r = slice(r[0], r[-1] + 1)
                a, b = g[r], v[r]
                close = np.isfinite(rough.query(a.reshape(-1, 3), distance_upper_bound=2 * step + 16)[0])
                close = close.reshape(b.shape)
                if not close.any():
                    continue
                a = np.where((close & np.isfinite(b))[..., None], a, -1e4)
                c = np.nonzero(close.any(0))[0]
                c = slice(c[0], c[-1] + 1)
                a, b = a[:, c], b[:, c]
                if min(b.shape) < 2:
                    continue
                f = max(int(round(step / 2.5)), 1)
                a[..., 0] = np.where(a[..., 0] < -1e3, -1, a[..., 0] + 100)  # upsample() takes z < 0 as missing
                X, there = render.upsample(a, f)
                i, j = np.nonzero(there)
                X = X[there]
                X[:, 0] -= 100
                v0 = b[np.minimum((i + f // 2) // f, len(b) - 1), np.minimum((j + f // 2) // f, b.shape[1] - 1)]
                u = np.isfinite(v0)
                Q.append(X[u].astype(np.float32))
                V.append(v0[u])
            if not Q:
                continue
            Q, V = np.concatenate(Q), np.concatenate(V)
            d, j = cKDTree(Q, balanced_tree=False, compact_nodes=False).query(
                P[m], distance_upper_bound=near, workers=4
            )
            ok[m] = np.isfinite(d)
            j = np.minimum(j, len(Q) - 1)
            W[m] = V[j] + wrap(t[m] - V[j])
        return W, None, ok


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('scroll', choices=('PHerc0139', 'PHercParis4'))
    p.add_argument('root')
    p.add_argument('work')
    p.add_argument('surfaces', nargs='+', metavar='NAME=TOOL:FOLDER[@MATRIX]')
    p.add_argument('--json', help='write the scores here')
    a = p.parse_args()
    with open(f'{a.work}/region.json') as f:
        me = json.load(f)
    paris = a.scroll == 'PHercParis4'
    axis = f'{a.root}/paris4/umbilicus.json' if paris else f'{winding.HERE}/PHerc0139_axis_9um.json'
    s = Scroll(
        me['path'],
        me['origin'],
        me['shape'],
        io.load_umbilicus(axis),
        a.work,
        me['level'],
        hand=me['hand'],
        second=me.get('second'),
        log=None,
    )
    if paris:
        t = papyrus.tiles(f'{a.root}/paris4', s)
        on = t['contrast'][t['tile']] > papyrus.CLEAR
        P, V = t['P'], t['v']
    else:
        P, V, L = winding.traces(a.root, s)
        k = (P[:, 1:] >= 0).all(1) & (P[:, 1:] < s.shape[1:]).all(1)
        P, V, L = P[k], V[k], L[k]
        group = (L > 43).astype(int)
        good = ~winding.contradicting(P, V, group, s.slab)
        i = np.random.default_rng(0).choice(good.sum(), min(good.sum(), 1000000), replace=False)
        P, V, group = P[good][i], V[good][i], group[good][i]
    out = {}
    for one in a.surfaces:
        name, rest = one.split('=', 1)
        tool, folder = rest.split(':', 1)
        folder, _, to = folder.partition('@')
        solved = Surfaces(s, tool, folder, np.array(json.load(open(to))) if to else None)
        W, _, near = solved(P)
        if paris:
            r = papyrus.shares(t, on, W, near)
            for q in r.values():
                q['of_all'] = q['exact'] * q['scored']
            r['pairs'] = papyrus.pairs(t, on, W, near)
            print(
                f'{name:12}',
                *(
                    f'{k}: right {100 * r[k]["exact"]:.1f}, within one {100 * r[k]["within_one"]:.1f}, covered {100 * r[k]["scored"]:.1f}, right of all {100 * r[k]["of_all"]:.1f};'
                    for k in ('on_papyrus', 'elsewhere')
                ),
                *(f'{k}: {100 * v["right"]:.1f};' for k, v in r['pairs'].items()),
            )
        else:
            r = winding.score(W, V, group, near, (P[:, 0] // s.slab).astype(int))
            r['covered'] = float(near.mean())
            r['of_all'] = r['exact'] * r['covered']
            print(
                f'{name:12} right {100 * r["exact"]:.1f}, within one {100 * r["within_one"]:.1f}, covered {100 * r["covered"]:.1f}, right of all {100 * r["of_all"]:.1f}; by slab {r["exact_by_slab"]}'
            )
        out[name] = r
    if a.json:
        with open(a.json, 'w') as f:
            json.dump(out, f, indent=1)


if __name__ == '__main__':
    main()
