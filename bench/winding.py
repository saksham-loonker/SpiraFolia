"""Whole cross-section test: is every wrap of PHerc0139 given the right winding number?

    python bench/bench.py traces ROOT                          once, if not done yet
    python bench/winding.py ROOT Z [--workers 4] [--out DIR]   solve the slab Z .. Z + 256 as one region and score it

The scroll team traced wraps w023 to w059 through a full turn each. The truth is built from those traces only: every trace
is unwrapped by its angle around the axis, and whole-turn offsets between traces come from where they lie on each other.
Two truths are reported, because w042 mostly lies on w041 and w046 on w045 although their names say they are one wrap
apart: the geometry of the traces, and the numbering in their names. `exact` uses one offset for the whole slab.
`exact_per_side` uses one for w023 to w039 and one for w047 to w059, so it does not depend on how many wraps there are in
the disputed stretch between them. `exact_per_sheet` gives every connected sheet its own offset. Needs about 10 GB of memory."""
import argparse
import glob
import json
import os
import re
import sys
import numpy as np
import tifffile
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from foliation import graph, io, mesh, pipeline  # noqa: E402

URL = 'https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/representations/predictions/surfaces/20250728140407-surface-20260413222639-surface-m7-L0-th0.2.zarr'
SIZE = (256, 2816, 3712); YX = (2048, 1280)


def samples(root, o, axis):
    """Trace points in the slab (every half node, about 10 voxels), their label, column and angle."""
    P, L, C = [], [], []
    for p in sorted(glob.glob(f'{root}/traces/PHerc0139/*')):
        w = re.search(r'__w(\d+)_', os.path.basename(p))
        if not w: continue
        A = np.stack([tifffile.imread(f'{p}/{a}.tif') for a in 'zyx'], -1).astype(np.float64); v = (A > 0).all(-1); q = v[:-1, :-1] & v[1:, :-1] & v[:-1, 1:] & v[1:, 1:]
        for a in (0.0, 0.5):
            for b in (0.0, 0.5):
                B = A[:-1, :-1] * (1 - a) * (1 - b) + A[1:, :-1] * a * (1 - b) + A[:-1, 1:] * (1 - a) * b + A[1:, 1:] * a * b
                k = q & (B[..., 0] >= o[0] + 4) & (B[..., 0] < o[0] + SIZE[0] - 4); P.append(B[k] - o); L.append(np.full(k.sum(), int(w[1]))); C.append(np.nonzero(k)[1])
    P, L, C = map(np.concatenate, (P, L, C)); return P, L, C, axis.turn(P)


def truth(P, L, C, t):
    """Continuous winding of every trace point, from the traces alone. Also the offsets between consecutive labels."""
    labs = np.unique(L).tolist(); U = np.zeros(len(P)); I = {l: np.nonzero(L == l)[0] for l in labs}; R = 2 * np.pi * 1200
    for l in labs:                                             # unwrap the angle along the columns of the trace
        k = I[l]; n = C[k].max() + 1; z = np.bincount(C[k], np.cos(2 * np.pi * t[k]), n) + 1j * np.bincount(C[k], np.sin(2 * np.pi * t[k]), n); a = np.full(n, np.nan); s = np.abs(z) > 0
        a[s] = np.unwrap(np.angle(z[s])) / (2 * np.pi); b = a[C[k]]; U[k] = b + (t[k] - b + 0.5) % 1 - 0.5
    T = {l: cKDTree(np.c_[P[I[l], 0], U[I[l]] * R]) for l in labs}; D = {}
    for x, a in enumerate(labs):
        for b in labs[x + 1:x + 4]:                            # the same spot of one sheet, if b is shifted by k turns: how far apart are the traces?
            for k in range(-4, 5):
                d, i = T[a].query(np.c_[P[I[b], 0], (U[I[b]] + k) * R], distance_upper_bound=12); f = np.isfinite(d)
                if f.sum() >= 60: D.setdefault((a, b), {})[k] = (float(np.median(np.linalg.norm(P[I[a]][i[f]] - P[I[b]][f], axis=1))), int(f.sum()))
    full = [max(o.values(), key=lambda q: q[1])[0] for (a, b), o in D.items() if b == a + 1]; pitch = float(np.median([m for m in full if m > 9])); off = {labs[0]: 0}
    for a, b in zip(labs[:-1], labs[1:]):
        k, (m, _) = min(D[a, b].items(), key=lambda q: q[1][0])
        if m >= 9: k, (m, _) = max(D[a, b].items(), key=lambda q: q[1][1]); k += max(1, round(m / pitch))        # lying on each other nowhere: stacked
        off[b] = off[a] + k
    bad = 0
    for (a, b), o in D.items():                                # check against second and third neighbours
        if b > a + 1: k, (m, _) = max(o.items(), key=lambda q: q[1][1]); bad += not 0.5 < m / pitch / max(abs(off[b] - off[a] - k), 1) < 1.9
    V = U + np.array([off[l] for l in labs])[np.searchsorted(labs, L)]; return V, bad, len(D) - len(labs) + 1


def named(V, L):
    """The numbering in the names: w042 lies on w041 and w046 on w045 for most of a turn, but each is meant to be one wrap further out."""
    return V + (L >= 42) + (L == 46)


def report(W, V, L, name, sheet):
    e = np.rint(W - V).astype(int); u, c = np.unique(e, return_counts=True); e -= u[c.argmax()]; q = c / c.sum(); k = (L < 40) | (L > 46)
    hit = lambda b: np.unique(e[b], return_counts=True)[1].max(); sides = [L < 40, L > 46]
    r = dict(truth=name, exact=float(np.mean(e == 0)), within_one=float(np.mean(abs(e) <= 1)), exact_without_w040_w046=float(np.mean(e[k] == 0)), pairs=float((q ** 2).sum()),
             exact_per_side=float(sum(map(hit, sides)) / sum(b.sum() for b in sides)),
             exact_per_sheet=float(sum(hit(sheet == j) for j in np.unique(sheet)) / len(e)),
             usual_offset={int(l): int(np.median(e[L == l])) for l in np.unique(L)}); print(json.dumps(r)); return r


def main():
    p = argparse.ArgumentParser(); p.add_argument('root'); p.add_argument('z', type=int); p.add_argument('--workers', type=int, default=4); p.add_argument('--out'); a = p.parse_args()
    o = np.array([a.z, *YX]); f = io.load_umbilicus(os.path.join(HERE, 'PHerc0139_axis_9um.json')); ax = graph.Axis(lambda z: f(np.asarray(z) + o[0]) - o, None)
    m = pipeline.sheets(pipeline.Region(URL, o, SIZE), SIZE, axis=ax, join=True, workers=a.workers, fill=100.0)     # finds the direction of winding, too
    big = int(m.area.argmax()); w = m.W[m.comp == big]; print('largest sheet: %.1f of %.1f million square voxels, windings %.1f to %.1f' % (m.area[big] / 1e6, m.area.sum() / 1e6, w.min(), w.max()))
    P, L, C, t = samples(a.root, o, ax); V, bad, n = truth(P, L, C, t); print(f'{len(P)} trace points; {n - bad} of {n} checks on second and third neighbours agree')
    d, i = cKDTree(m.V, balanced_tree=False, compact_nodes=False).query(P, distance_upper_bound=3, workers=-1); ok = np.isfinite(d); print('trace points within 3 voxels of the mesh: %.3f' % ok.mean())
    r = [report(m.W[i[ok]], T[ok], L[ok], s, m.comp[i[ok]]) for s, T in (('geometry of the traces', V), ('numbering of the traces', named(V, L)))]
    if a.out:
        os.makedirs(a.out, exist_ok=True); k = np.abs(m.V[:, 0] - SIZE[0] / 2) < 1.2; np.savez_compressed(os.path.join(a.out, 'points.npz'), P=P[ok], W=m.W[i[ok]], sheet=m.comp[i[ok]], true=V[ok], label=L[ok]); np.savez_compressed(os.path.join(a.out, 'section.npz'), V=m.V[k], W=m.W[k], P=P, true=V, label=L)      # middle slice, for figures
        for n, k in enumerate(np.argsort(-m.area)[:12]):       # the largest sheets as flat strips
            g, conf, d = mesh.surface(m, k, 10.0, 8.0); w = m.W[m.comp == k]; g[g[..., 0] >= 0] += o; d = dict(d, area=float(m.area[k]), winding=[float(w.min()), float(w.max())]); print('strip %d: %d voxels long, windings %.1f to %.1f' % (n, g.shape[1] * 10, *d['winding']), d)
            io.write_tifxyz(os.path.join(a.out, f'strip{n:02d}'), g, 10.0, f'PHerc0139_z{a.z}_{n:02d}', dict(foliation=d))
        json.dump(r, open(os.path.join(a.out, 'winding.json'), 'w'), indent=1)


if __name__ == '__main__': main()
