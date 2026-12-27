"""Per reference point: what foliation's and sheetwalk's written surfaces say, and where that answer comes from.

    python dev/projD/points.py S Z OUT.npz [--ours FOLDER]

S is the folder that holds btest/, p4/ and pub/. Z is a development height (8320 or 9984), nothing else. The query is that of
bench/surfaces.py (same grids, same upsampling, same 3 voxels); this one also returns the surface the nearest point is on and
the grid cell, and from that turn, piece, support and the distance to the nearest bridged cell and to the surface's edge."""

import argparse
import glob
import json
import os
import re
import sys
import numpy as np
import tifffile
from scipy.ndimage import distance_transform_edt, label
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..', 'bench'), os.path.join(HERE, '..', '..')]
import papyrus  # noqa: E402
import surfaces  # noqa: E402
import winding  # noqa: E402
from foliation import io, render  # noqa: E402
from foliation.scroll import Scroll  # noqa: E402

wrap = winding.wrap


def corrected(d, g, ok, s, number, corrections):
    """Winding of every node of a sheetwalk surface with jury's saved whole-turn corrections (github.com/RaduGoga/jury,
    scripts/corrections.py: folder number + turns so far + correction; 127 where there is none). `running` is that of
    jury/surfaces.py lines 61-72, written out here; a node without a correction gets the surface's median one."""
    more = tifffile.imread(f'{corrections}/{os.path.basename(d)}.tif').astype(np.float64)
    assert more.shape == ok.shape
    turn = np.where(ok, s.axis.turn(np.where(ok[..., None], g, 0.0)) % 1, np.nan)
    there = np.isfinite(turn)
    known = np.flatnonzero(there.sum(0) > 0)
    circle = np.exp(2j * np.pi * np.where(there, turn, 0)) * there
    middle = np.unwrap(np.angle(circle[:, known].sum(0))) / (2 * np.pi)
    middle -= np.floor(np.median(middle))
    column = np.full(turn.shape[1], np.nan)
    column[known] = middle
    run = number + turn + np.round(column[None] - turn)
    have = ok & (more != 127)
    if not have.any():
        return None
    return run + np.where(have, more, np.median(more[have]))


def grids(tool, folder, s, corrections=None):
    """As surfaces.grids, one surface folder at a time, with the support and edge distance of every grid point."""
    for d in sorted({os.path.dirname(f) for f in glob.glob(folder + '/**/x.tif', recursive=True)}):
        with open(d + '/meta.json') as f:
            meta = json.load(f)
        g = io.read_tifxyz(d)[0].astype(np.float64)
        ok = (g > 0).all(-1)
        g = g - s.origin
        fixed = corrected(d, g, ok, s, surfaces.number(tool, d, meta), corrections) if corrections else None
        k = ok & (g[..., 0] > -40) & (g[..., 0] < s.shape[0] + 40)
        if not k.any():
            continue
        r, c = np.nonzero(k.any(1))[0], np.nonzero(k.any(0))[0]
        r, c = slice(max(r[0] - 1, 0), r[-1] + 2), slice(max(c[0] - 1, 0), c[-1] + 2)
        g, ok = g[r, c], k[r, c]
        if fixed is not None:
            fixed = fixed[r, c]
        if min(ok.shape) < 2:
            continue
        step = 1 / meta['scale'][0]
        V = np.full(ok.shape, np.nan)
        part, m = label(ok)
        n = surfaces.number(tool, d, meta) + surfaces.CUT[tool] + 0.5
        for i in range(1, m + 1):
            q = part == i
            if q.sum() < 4:
                continue
            v = winding.walk(s.axis.turn(g[q]), q)
            V[q] = v + np.rint(np.median(n - v))
        if fixed is not None:
            V = V + np.rint(fixed - V)
        g[~ok] = -1e4
        info = dict(name=os.path.basename(d), turn=surfaces.number(tool, d, meta), points=int(ok.sum()))
        extra = dict(edge=distance_transform_edt(np.pad(ok, 1))[1:-1, 1:-1] * step)
        f = d + '/support.tif'
        if os.path.exists(f):
            sup = tifffile.imread(f)[r, c].astype(np.float64) / 255
            bridged = ok & (sup < 0.5)
            extra['support'] = sup
            extra['hole'] = distance_transform_edt(~bridged) * step if bridged.any() else np.full(ok.shape, 1e9)
            info['bridged'] = float(bridged.sum() / ok.sum())
        yield g, V, step, info, extra


def query(s, G, P, near=3.0):
    """Surfaces.__call__ of bench/surfaces.py, also returning (surface, row, column) of the nearest point."""
    W, ok = np.zeros(len(P)), np.zeros(len(P), bool)
    who = np.full((len(P), 3), -1, np.int32)
    t = s.axis.turn(P)
    at = (P[:, 0] // 256).astype(int)
    for k in np.unique(at):
        m = np.nonzero(at == k)[0]
        rough = cKDTree(np.unique((P[m] // 16).astype(int), axis=0) * 16.0 + 8)
        Q, V, I = [], [], []
        for sid, (g, v, step, _, _) in enumerate(G):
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
            a[..., 0] = np.where(a[..., 0] < -1e3, -1, a[..., 0] + 100)
            X, there = render.upsample(a, f)
            i, j = np.nonzero(there)
            X = X[there]
            X[:, 0] -= 100
            ci = np.minimum((i + f // 2) // f, len(b) - 1)
            cj = np.minimum((j + f // 2) // f, b.shape[1] - 1)
            v0 = b[ci, cj]
            u = np.isfinite(v0)
            Q.append(X[u].astype(np.float32))
            V.append(v0[u])
            I.append(np.stack([np.full(u.sum(), sid), ci[u] + r.start, cj[u] + c.start], 1).astype(np.int32))
        if not Q:
            continue
        Q, V, I = np.concatenate(Q), np.concatenate(V), np.concatenate(I)
        d, j = cKDTree(Q, balanced_tree=False, compact_nodes=False).query(P[m], distance_upper_bound=near, workers=2)
        ok[m] = np.isfinite(d)
        j = np.minimum(j, len(Q) - 1)
        W[m] = V[j] + wrap(t[m] - V[j])
        who[m] = np.where(ok[m][:, None], I[j], -1)
    return W, ok, who


def scroll(S, z):
    assert z in (8320, 9984), 'development heights only'
    work = f'{S}/p4/off{z}'
    with open(f'{work}/region.json') as f:
        me = json.load(f)
    return Scroll(
        me['path'],
        me['origin'],
        me['shape'],
        io.load_umbilicus(f'{S}/btest/paris4/umbilicus.json'),
        work,
        me['level'],
        hand=me['hand'],
        second=me.get('second'),
        log=None,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('S')
    p.add_argument('z', type=int)
    p.add_argument('out')
    p.add_argument('--ours')
    p.add_argument('--only-ours', action='store_true')
    p.add_argument('--jury', help='folder corrections/paris4/sheetwalk of jury: also score sheetwalk with them applied')
    a = p.parse_args()
    s = scroll(a.S, a.z)
    t = papyrus.tiles(f'{a.S}/btest/paris4', s)
    on = t['contrast'][t['tile']] > papyrus.CLEAR
    P = t['P']
    out = dict(P=P, v=t['v'], h=t['h'], tile=t['tile'], weight=t['weight'], on=on)
    tools = {'ours': ('foliation', a.ours or f'{a.S}/p4/out{a.z}'), 'sw': ('sheetwalk', f'{a.S}/pub/sw/p4')}
    if a.only_ours:
        tools.pop('sw')
    if a.jury:
        tools['swj'] = ('sheetwalk', f'{a.S}/pub/sw/p4')
    for key, (tool, folder) in tools.items():
        G = list(grids(tool, folder, s, a.jury if key == 'swj' else None))
        W, near, who = query(s, G, P)
        out[key + '_W'], out[key + '_near'], out[key + '_who'] = W, near, who
        out[key + '_info'] = json.dumps([q[3] for q in G])
        for name in ('edge', 'support', 'hole'):
            x = np.full(len(P), np.nan)
            for sid, q in enumerate(G):
                if name in q[4]:
                    m = who[:, 0] == sid
                    x[m] = q[4][name][who[m, 1], who[m, 2]]
            out[f'{key}_{name}'] = x
        r = papyrus.shares(t, on, W, near)
        r['pairs'] = papyrus.pairs(t, on, W, near)
        q = r['on_papyrus']
        print(
            a.z, key, f'right {100 * q["exact"]:.2f} within one {100 * q["within_one"]:.2f} covered {100 * q["scored"]:.2f};',
            *(f'{k}: {100 * v["right"]:.2f} ({v["pairs"]});' for k, v in r['pairs'].items()), flush=True
        )
        del G
    np.savez(a.out, **out)
    import resource

    print('peak GB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6)


if __name__ == '__main__':
    main()
