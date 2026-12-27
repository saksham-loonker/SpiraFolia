"""Score fits of the team's spiral fitter (villa, spiral-fitting/fit_spiral.py) against hand-made references.

    python bench/spiralfit.py REFS Z0 Z1 NAME=MESHES [NAME=MESHES ...] [--patches DIR] [--out J]

REFS is ROOT/paris4 as bench/winding.py downloads it (hand points, hand-made segments, umbilicus). MESHES is the folder
a fit writes its windings to (.../meshes/fitted*, one tifxyz wNNN per winding; the _spliced ones are ignored unless
--spliced). The rules are those bench/winding.py applies to the team's own fit: the winding of a point is that of the
nearest vertex within 20 voxels, hand-made segments get one offset each, hand-placed points are judged by the steps
between successive points and need none. Every fit is also scored on the points all of them cover ("common").
With --patches (the verified patches the fits were given), segments are scored again on the points that lie more than
3 voxels from every patch, since a patch cut from a reference hands the answer to the fit."""

import argparse
import glob
import json
import os
import re
import sys
from functools import partial
from types import SimpleNamespace

import numpy as np
import tifffile
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import winding  # noqa: E402
from foliation import graph, io  # noqa: E402


def region(refs, z0, z1):
    """What the functions of bench/winding.py need to know about the region: origin, shape, axis."""
    origin = np.array([z0, 0, 0])
    centre = io.load_umbilicus(os.path.join(refs, 'umbilicus.json'))
    moved = partial(lambda z, c, o: c(z + o[0]) - o, c=centre, o=origin)
    return SimpleNamespace(origin=origin, shape=(z1 - z0, 100000, 100000), axis=graph.Axis(moved, 1))


def load_fit(meshes, s, spliced=False):
    """(points relative to the region, continuous winding, winding id) of the fit's surfaces in the region.

    The windings are put back into spiral order (inner to outer along the columns, by the grid_orientation of each
    meta.json) and laid side by side, so that angles unwrap along one long sheet, as for the team's published mesh."""
    pat = re.compile(r'^w(\d+)' + ('_spliced' if spliced else '') + r'(_(?!spliced).*)?$')
    found = {}
    for d in glob.glob(os.path.join(meshes, 'w*')):
        m = pat.match(os.path.basename(d))
        if m and (spliced or '_spliced' not in os.path.basename(d)):
            found[int(m[1])] = d
    if not found:
        raise FileNotFoundError(f'no winding meshes in {meshes}')
    grids = []
    for w in sorted(found):
        d = found[w]
        g = np.stack([tifffile.imread(os.path.join(d, c + '.tif')) for c in 'zyx'], -1).astype(np.float64)
        o = json.load(open(os.path.join(d, 'meta.json'))).get('grid_orientation')
        if o is not None:  # the export layout: columns reversed, rows too where z runs bottom to top
            g = g[:: -1 if o.get('z_direction_is_top_to_bottom') is False else 1, ::-1]
        grids.append(g)
    rows = max(len(g) for g in grids)
    grids = [np.pad(g, ((0, rows - len(g)), (0, 0), (0, 0)), constant_values=-1) for g in grids]
    G = np.concatenate(grids, 1)
    W = np.concatenate([np.full(g.shape[1], w) for w, g in zip(sorted(found), grids)])
    r, c = np.nonzero((G[..., 0] >= s.origin[0]) & (G[..., 0] < s.origin[0] + s.shape[0]))
    P = G[r, c] - s.origin
    return P, winding.unwrapped(s.axis.turn(P), c), W[c]


def common_of(fits):
    """For every fit, a function like nearest() that answers only where all fits have a surface."""

    def one(name):
        def at(Q, *_):
            answers = {n: f(Q) for n, f in fits.items()}
            ok = np.logical_and.reduce([a[2] for a in answers.values()])
            return answers[name][0], None, ok

        return at

    return {n: one(n) for n in fits}


def near_patches(folder, s, Q, reach=3.0, block=32):
    """Which of the points lie within `reach` voxels of one of the patches. Each patch is refined a block of cells at a
    time, and only where its block comes near a point, so that large patches fit in memory."""
    near = np.zeros(len(Q), bool)
    tree = cKDTree(Q)
    for d in sorted(glob.glob(os.path.join(folder, '*', 'x.tif'))):
        g, meta = io.read_tifxyz(os.path.dirname(d))
        if min(g.shape[:2]) < 2:
            continue
        k = max(int(round(1 / meta['scale'][0] / 2.0)), 1)
        for i in range(0, g.shape[0] - 1, block):
            for j in range(0, g.shape[1] - 1, block):
                t = g[i : i + block + 1, j : j + block + 1].astype(np.float64)
                ok = (t > 0).all(-1)
                if not ok.any():
                    continue
                t[ok] -= s.origin
                t[~ok] = -1e9
                lo, hi = t[ok].min(0) - reach, t[ok].max(0) + reach
                if len(tree.query_ball_point((lo + hi) / 2, np.linalg.norm(hi - lo) / 2)) == 0:
                    continue
                G = np.where(ok[..., None], t, np.nan)
                h, w = (t.shape[0] - 1) * k + 1, (t.shape[1] - 1) * k + 1
                r, c = np.meshgrid(np.arange(h) / k, np.arange(w) / k, indexing='ij')
                r0, c0 = np.minimum(r.astype(int), t.shape[0] - 2), np.minimum(c.astype(int), t.shape[1] - 2)
                u, v = (r - r0)[..., None], (c - c0)[..., None]
                X = (1 - u) * ((1 - v) * G[r0, c0] + v * G[r0, c0 + 1]) + u * ((1 - v) * G[r0 + 1, c0] + v * G[r0 + 1, c0 + 1])
                P = X[np.isfinite(X).all(-1)]
                m = np.nonzero(((Q >= lo) & (Q <= hi)).all(1) & ~near)[0]
                if len(m) and len(P):
                    near[m] = np.isfinite(cKDTree(P).query(Q[m], distance_upper_bound=reach, workers=2)[0])
    return near


def segment_points(refs, s):
    """Every second node of each hand-made segment inside the region, with its winding walked over the grid."""
    for h in winding.HAND:
        A = np.stack([tifffile.imread(os.path.join(refs, h, n + '.tif'))[::2, ::2] for n in 'zyx'], -1)
        A = A.astype(np.float64)
        ok = (A > 0).all(-1)
        A = A / 4 - s.origin
        ok &= ((A >= 0) & (A < s.shape)).all(-1)
        if ok.sum() < 500:
            continue
        Q = A[ok]
        V = winding.walk(s.axis.turn(Q), ok)
        yield h, Q[np.isfinite(V)], V[np.isfinite(V)]


def segments(refs, s, fits, patches=None):
    out = {}
    for h, Q, V in segment_points(refs, s):
        answers = {n: f(Q) for n, f in fits.items()}
        ok = np.logical_and.reduce([a[2] for a in answers.values()])
        sets = dict(own={n: a[2] for n, a in answers.items()}, common={n: ok for n in fits})
        if patches:
            off = ~near_patches(patches, s, Q)
            sets['off_patches'] = {n: ok & off for n in fits}
        g = np.zeros(len(Q), int)
        for kind, masks in sets.items():
            for n, m in masks.items():
                if m.any():
                    r = winding.score(answers[n][0], V, g, m, g)
                    del r['exact_by_slab']
                    r['offered'] = len(Q)
                    out.setdefault(kind, {}).setdefault(n, {})[h] = r
    return {
        kind: {
            n: dict(
                points=(total := sum(r['points'] for r in each.values())),
                covered=total / sum(r['offered'] for r in each.values()),
                exact=sum(r['exact'] * r['points'] for r in each.values()) / total,
                within_one=sum(r['within_one'] * r['points'] for r in each.values()) / total,
                each=each,
            )
            for n, each in v.items()
        }
        for kind, v in out.items()
    }


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('refs')
    p.add_argument('z0', type=int)
    p.add_argument('z1', type=int)
    p.add_argument('fits', nargs='+', metavar='NAME=MESHES')
    p.add_argument('--patches')
    p.add_argument('--spliced', action='store_true', help='score the meshes with the patches spliced in')
    p.add_argument('--out')
    a = p.parse_args(argv)
    s = region(a.refs, a.z0, a.z1)
    fits = {}
    for item in a.fits:
        name, folder = item.split('=', 1)
        P, V, _ = load_fit(folder, s, a.spliced)
        fits[name] = winding.nearest(P, V, s)
    r = dict(z=[a.z0, a.z1], spliced=a.spliced)
    r['hand_points'] = dict(
        own={n: winding.hand_points(a.refs, s, f) for n, f in fits.items()},
        common={n: winding.hand_points(a.refs, s, f) for n, f in common_of(fits).items()},
    )
    print(json.dumps(r['hand_points'], indent=1))
    r['segments'] = segments(a.refs, s, fits, a.patches)
    for kind, v in r['segments'].items():
        for n, x in v.items():
            print(kind, n, {k: x[k] for k in ('points', 'covered', 'exact', 'within_one')})
    if a.out:
        json.dump(r, open(a.out, 'w'), indent=1)
    return r


if __name__ == '__main__':
    main()
