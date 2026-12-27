"""Which written pieces are right? The points and rule of surfaces.py on Scroll 1, with every covered point traced to its piece.

    python bench/pieces.py ROOT WORK FOLDER [--json OUT]

FOLDER holds foliation's surfaces (wNNN_R, R = 0 for the largest piece of turn NNN). Each hand-made segment gets one offset, the
most common difference over ALL covered points of that segment on papyrus, exactly as surfaces.py does; then the points are
split by the piece they fall on: the largest piece of their turn or a smaller one. If a piece has confidence.tif (per vertex)
and turns.json gives a per-piece confidence, the share of right points is also given by confidence (deciles and the AUC: the
chance that a right point has a higher confidence than a wrong one). Nothing here changes a surface or a number."""

import argparse
import glob
import json
import os
import sys
import numpy as np
from scipy.ndimage import label
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import papyrus  # noqa: E402
import surfaces  # noqa: E402
import winding  # noqa: E402
from foliation import io, render  # noqa: E402
from foliation.scroll import Scroll  # noqa: E402

wrap = winding.wrap


def grids(folder, s):
    """As surfaces.grids for foliation, with the piece's index, its rank R and per-vertex confidence (nan if none)."""
    names = sorted({os.path.dirname(f) for f in glob.glob(folder + '/**/x.tif', recursive=True)})
    for idx, d in enumerate(names):
        with open(d + '/meta.json') as f:
            meta = json.load(f)
        g = io.read_tifxyz(d)[0].astype(np.float64)
        c = (
            __import__('tifffile').imread(d + '/confidence.tif').astype(np.float64)
            if os.path.exists(d + '/confidence.tif')
            else None
        )
        c = np.full(g.shape[:2], np.nan) if c is None else c
        ok = (g > 0).all(-1)
        g = g - s.origin
        k = ok & (g[..., 0] > -40) & (g[..., 0] < s.shape[0] + 40)
        if not k.any():
            continue
        r, cc = np.nonzero(k.any(1))[0], np.nonzero(k.any(0))[0]
        r, cc = slice(max(r[0] - 1, 0), r[-1] + 2), slice(max(cc[0] - 1, 0), cc[-1] + 2)
        g, ok, c = g[r, cc], k[r, cc], c[r, cc]
        if min(ok.shape) < 2:
            continue
        V = np.full(ok.shape, np.nan)
        part, m = label(ok)
        n = meta['foliation']['turn'] + surfaces.CUT['foliation'] + 0.5
        for i in range(1, m + 1):
            q = part == i
            if q.sum() < 4:
                continue
            v = winding.walk(s.axis.turn(g[q]), q)
            V[q] = v + np.rint(np.median(n - v))
        g[~ok] = -1e4
        yield g, V, c, idx, int(os.path.basename(d).split('_')[1]), 1 / meta['scale'][0], os.path.basename(d)


def nearest(s, G, P, near=3.0):
    """Winding, piece index, rank and confidence of the nearest surface point within `near` voxels (as Surfaces.__call__)."""
    W, ok = np.zeros(len(P)), np.zeros(len(P), bool)
    piece, rank, conf = np.full(len(P), -1), np.full(len(P), -1), np.full(len(P), np.nan)
    t = s.axis.turn(P)
    at = (P[:, 0] // 256).astype(int)
    for k in np.unique(at):
        m = np.nonzero(at == k)[0]
        rough = cKDTree(np.unique((P[m] // 16).astype(int), axis=0) * 16.0 + 8)
        Q, V, I, R, C = [], [], [], [], []
        for g, v, c, idx, rk, step, _ in G:
            r = np.nonzero(((g[..., 0] >= 256 * k - 30) & (g[..., 0] <= 256 * k + 286)).any(1))[0]
            if len(r) < 2:
                continue
            r = slice(r[0], r[-1] + 1)
            a, b, cf = g[r], v[r], c[r]
            close = np.isfinite(rough.query(a.reshape(-1, 3), distance_upper_bound=2 * step + 16)[0]).reshape(b.shape)
            if not close.any():
                continue
            a = np.where((close & np.isfinite(b))[..., None], a, -1e4)
            cc = np.nonzero(close.any(0))[0]
            cc = slice(cc[0], cc[-1] + 1)
            a, b, cf = a[:, cc], b[:, cc], cf[:, cc]
            if min(b.shape) < 2:
                continue
            f = max(int(round(step / 2.5)), 1)
            a[..., 0] = np.where(a[..., 0] < -1e3, -1, a[..., 0] + 100)
            X, there = render.upsample(a, f)
            i, j = np.nonzero(there)
            X = X[there]
            X[:, 0] -= 100
            ii, jj = np.minimum((i + f // 2) // f, len(b) - 1), np.minimum((j + f // 2) // f, b.shape[1] - 1)
            v0 = b[ii, jj]
            u = np.isfinite(v0)
            Q.append(X[u].astype(np.float32))
            V.append(v0[u])
            C.append(cf[ii, jj][u])
            I.append(np.full(u.sum(), idx))
            R.append(np.full(u.sum(), rk))
        if not Q:
            continue
        Q, V, I, R, C = map(np.concatenate, (Q, V, I, R, C))
        d, j = cKDTree(Q, balanced_tree=False, compact_nodes=False).query(P[m], distance_upper_bound=near, workers=4)
        ok[m] = np.isfinite(d)
        j = np.minimum(j, len(Q) - 1)
        W[m] = V[j] + wrap(t[m] - V[j])
        piece[m], rank[m], conf[m] = np.where(ok[m], I[j], -1), np.where(ok[m], R[j], -1), np.where(ok[m], C[j], np.nan)
    return W, ok, piece, rank, conf


def right(t, on, W, near):
    """Per point: True if right, with the offset of surfaces.py (most common difference per segment over covered points)."""
    out = np.zeros(len(W), bool)
    for h in np.unique(t['h']):
        g = on & (t['h'] == h) & np.isfinite(t['v']) & near
        if g.sum() < 300:
            continue
        d = np.rint(W[g] - t['v'][g]).astype(int)
        u, c = np.unique(d, return_counts=True)
        out[np.nonzero(g)[0][d == u[c.argmax()]]] = True
    return out


def auc(score, ok):
    """Chance that a right point scores higher than a wrong one (ties count half)."""
    from scipy.stats import rankdata

    k = np.isfinite(score)
    s, y = score[k], ok[k]
    if y.all() or not y.any():
        return float('nan')
    r = rankdata(s)
    return float((r[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum()))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('root')
    p.add_argument('work')
    p.add_argument('folder')
    p.add_argument('--json')
    a = p.parse_args()
    me = json.load(open(f'{a.work}/region.json'))
    s = Scroll(
        me['path'],
        me['origin'],
        me['shape'],
        io.load_umbilicus(f'{a.root}/paris4/umbilicus.json'),
        a.work,
        me['level'],
        hand=me['hand'],
        log=None,
    )
    t = papyrus.tiles(f'{a.root}/paris4', s)
    on = t['contrast'][t['tile']] > papyrus.CLEAR
    G = list(grids(a.folder, s))
    names = {idx: name for *_, idx, _, _, name in G}
    W, near, piece, rank, conf = nearest(s, G, t['P'])
    ok = right(t, on, W, near)
    scored = np.zeros(len(W), bool)
    for h in np.unique(t['h']):
        g = on & (t['h'] == h) & np.isfinite(t['v']) & near
        scored |= g if g.sum() >= 300 else False
    wgt = t['weight']
    out = dict(points=int(scored.sum()))
    for name, k in (('all', scored), ('largest', scored & (rank == 0)), ('smaller', scored & (rank > 0))):
        out[name] = dict(
            points=int(k.sum()),
            weight=float(wgt[k].sum() / wgt[scored].sum()),
            right=float(wgt[k & ok].sum() / max(wgt[k].sum(), 1e-12)),
        )
    per = {}
    for i in np.unique(piece[scored]):
        k = scored & (piece == i)
        per[names[i]] = dict(points=int(k.sum()), right=float(wgt[k & ok].sum() / wgt[k].sum()))
    out['pieces'] = per
    tj = os.path.join(a.folder, 'turns.json')
    pc = {}
    if os.path.exists(tj):
        pc = {q['name']: q.get('confidence') for q in json.load(open(tj))['pieces'] if q.get('confidence') is not None}
    for label_, sc in (('vertex', conf), ('piece', np.array([pc.get(names.get(i), np.nan) for i in piece], float))):
        k = scored & np.isfinite(sc)
        if not k.any():
            continue
        e = np.quantile(sc[k], np.linspace(0, 1, 11))
        b = np.clip(np.searchsorted(e, sc[k], 'right') - 1, 0, 9)
        dec = [float(ok[k][b == j].mean()) if (b == j).any() else None for j in range(10)]
        out[f'by_{label_}_confidence'] = dict(
            points=int(k.sum()), auc=auc(sc[k], ok[k]), deciles=dec, edges=[float(x) for x in e]
        )
    print(json.dumps({k: v for k, v in out.items() if k != 'pieces'}, indent=1))
    if a.json:
        with open(a.json, 'w') as f:
            json.dump(out, f, indent=1)


if __name__ == '__main__':
    main()
