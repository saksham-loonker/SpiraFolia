"""Detached layers: a strip of papyrus lying between two wraps takes a number of its own and shifts everything outside it.

After a first solve, a sheet S of limited size is called detached if
  * most of its stackings that count one step lead to one inner wall A and one outer wall B (not S itself), and
  * around S (within `reach` voxels) A and B are also direct neighbours: stacking probes went from A straight to B, over a
    normal distance of at most `far` local pitches, although the solve counts two wraps between them.
A hole in a real wrap also lets probes through, but over about two pitches, which `far` rejects.
The variant `open` needs no direct neighbours: S lies between two walls and every broken contact of S leads to one of them or
there is none."""

import numpy as np
from scipy.spatial import cKDTree

GRID = 128  # voxels, cells in which the local distance between wraps is taken


def options(text):
    """'smax=8000,far=1.5,reach=40,share=0.2[,open=1]' -> dict, None if empty."""
    if not text:
        return None
    o = dict(smax=8000.0, far=1.5, reach=40.0, share=0.2, open=0.0, least=100.0)
    for p in text.split(','):
        k, v = p.split('=') if '=' in p else (p, 1)
        if k in o:
            o[k] = float(v)
        elif k != 'on':
            raise ValueError(f'unknown detach option {k}')
    return o


def local_pitch(C, i, dist, one):
    """Median distance of the stackings `one`, in the cell of every relation."""
    c = (C[i] // GRID).astype(np.int64)
    key = (c[:, 0] << 42) + (c[:, 1] << 21) + c[:, 2]
    k, d = key[one], dist[one]
    o = np.lexsort((d, k))
    k, d = k[o], d[o]
    u, start, n = np.unique(k, return_index=True, return_counts=True)
    if not len(u):
        return np.full(len(i), np.inf)
    med = d[start + n // 2]
    at = np.minimum(np.searchsorted(u, key), len(u) - 1)
    return np.where(u[at] == key, med[at], np.median(d))


def _best(s, other, w, ns):
    """For every sheet s the partner with the most weight, that weight and the share of s's weight it holds."""
    u, inv = np.unique(s * ns + other, return_inverse=True)
    W = np.bincount(inv, w, len(u))
    a = u // ns
    o = np.lexsort((-W, a))
    o = o[np.r_[True, a[o][1:] != a[o][:-1]]]
    best, weight = np.full(ns, -1), np.zeros(ns)
    best[a[o]], weight[a[o]] = u[o] % ns, W[o]
    return best, weight


def find(C, cnt, q, x, stack, cont, o):
    """C, cnt: patches; q: sheet of every patch; x: its number; stack = (inner, outer, weight, distance, jump at the cut);
    cont = (i, j, weight, d). Returns a mask over sheet ids and a dict of counts."""
    i, j, w, dist, sc = stack
    ns = int(q.max()) + 1
    size = np.bincount(q, cnt, ns)
    step = x[j] - x[i] - sc
    qi, qj = q[i], q[j]
    apart = qi != qj
    one = apart & (step == 1)
    small = (size < o['smax']) & (size >= o['least'])
    k = one & small[qj]
    A, wa = _best(qj[k], qi[k], w[k], ns)
    k = one & small[qi]
    B, wb = _best(qi[k], qj[k], w[k], ns)
    cand = np.nonzero(small & (A >= 0) & (B >= 0) & (A != B))[0]
    info = dict(sheets=ns, small=int(small.sum()), between_two_walls=len(cand))
    strip = np.zeros(ns, bool)
    if o['open']:
        ci, cj, cw, cd = cont
        broken = (q[ci] != q[cj]) & (cw > 0.05)
        a, b = np.r_[q[ci][broken], q[cj][broken]], np.r_[q[cj][broken], q[ci][broken]]
        other = (b != A[a]) & (b != B[a])
        third = np.zeros(ns, bool)
        third[a[other]] = True
        strip[cand[~third[cand]]] = True
    else:
        large = size >= o['smax']
        pitch = local_pitch(C, i, dist, one & large[qi] & large[qj])  # a strip's own half steps would lower it
        k = np.nonzero(apart & (step == 2) & (dist <= o['far'] * pitch))[0]
        key = qi[k] * ns + qj[k]
        order = np.argsort(key, kind='stable')
        key, k = key[order], k[order]
        by_sheet = np.argsort(q, kind='stable')
        ptr = np.r_[0, np.cumsum(np.bincount(q, minlength=ns))]
        for s in cand:
            want = A[s] * ns + B[s]
            lo, hi = np.searchsorted(key, want, 'left'), np.searchsorted(key, want, 'right')
            if lo == hi:
                continue
            r = k[lo:hi]
            tree = cKDTree(C[by_sheet[ptr[s] : ptr[s + 1]]])
            d = tree.query(C[i[r]], distance_upper_bound=o['reach'])[0]
            strip[s] = w[r][np.isfinite(d)].sum() >= o['share'] * min(wa[s], wb[s])
    info.update(strips=int(strip.sum()), points_in_strips=int(size[strip].sum()), points=int(size.sum()))
    return strip, info
