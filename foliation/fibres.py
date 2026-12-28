"""Papyrus fibres as evidence for the layer numbers.

A horizontal fibre runs along one wrap for centimetres, also through tears in which the surface prediction has nothing. Fibres
are traced in a published fibre prediction (presence and direction), cut into short pieces, and every piece becomes a node of
the solve: it is tied to the patches it lies on and to the next piece of the same fibre. A patch that was assigned to the
wrong fibre is outvoted by the others on its piece, and all terms stay convex in integer differences, so the optimum is still
certified. Only fibres that run around the scroll are used: they lie on the predicted surface, while the vertical ones lie
several voxels behind it, closer to the next wrap."""

import json
import os
import numba as nb
import numpy as np
from scipy.spatial import cKDTree
from . import io

HIGH, LOW, GAP = 150, 50, 4  # presence to start and to go on; steps a trace may cross without any
SHORTEST, PIECE = 20, 32  # points of a fibre; points per node of the solve
WEIGHT, ALONG = 3.0, 30.0  # weight of one point on a patch; between successive pieces
DEPTH, OFF, SIDE = 0.5, 3.5, 7.0  # of a fibre above the surface, tolerance, sideways, in voxels
wrap = lambda a: (a + 0.5) % 1 - 0.5


class Fibres:
    """A fibre prediction: `path` is the published *.lasagna.json. `to` (3 x 4, zyx) leads from its voxels to those of the
    surface prediction, or a number if both are the same scan at different resolutions."""

    def __init__(s, path, to=2.0):
        s.path = path
        s.to = np.c_[np.eye(3) * to, np.zeros(3)] if np.ndim(to) == 0 else np.asarray(to, float)
        if path.startswith('http'):
            import requests

            r = requests.get(path, timeout=60)
            r.raise_for_status()
            g = r.json()['groups']
            at = path.rsplit('/', 1)[0]
        else:
            with open(path) as f:
                g = json.load(f)['groups']
            at = os.path.dirname(path) or '.'
        s.at = [f'{at}/{g[c]["zarr"]}'.rsplit('/', 1) for c in ('presence', 'nx', 'ny')]

    def read(s, lo, hi):
        """The three channels in a box given in voxels of the surface prediction, and the first voxel read."""
        c = np.stack(np.meshgrid(*zip(lo, hi), indexing='ij'), -1).reshape(-1, 3)
        q = np.linalg.solve(s.to[:, :3], (c - s.to[:, 3]).T).T
        a, b = np.floor(q.min(0)).astype(int), np.ceil(q.max(0)).astype(int)
        return [io.Volume(*v).read(a, b) for v in s.at], a

    def points(s, p):
        return (p + 0.5) @ s.to[:, :3].T + s.to[:, 3]


@nb.njit(cache=True)
def _dir(X, Y, i, j, k):
    x, y = (X[i, j, k] - 127.5) / 127.5, (Y[i, j, k] - 127.5) / 127.5
    z = np.sqrt(max(0.0, 1 - x * x - y * y))
    m = np.sqrt(x * x + y * y + z * z) + 1e-9
    return z / m, y / m, x / m


@nb.njit(cache=True)
def _trace(P, X, Y, seeds, low, gap, cos, longest, shortest, cap):
    """Follow the ridge of P both ways from every seed that no earlier fibre covers."""
    n0, n1, n2 = P.shape
    seen = np.zeros(P.shape, np.uint8)  # 1: next to a fibre, no new seed; 2: on a fibre, no other enters
    out, fid = np.empty((cap, 3), np.float32), np.empty(cap, np.int32)
    buf, bg = np.empty((2, longest, 3), np.float32), np.empty((2, longest), np.int64)
    ln = np.zeros(2, np.int64)
    n = f = 0
    for s in range(len(seeds)):
        a, b, c = seeds[s]
        if seen[a, b, c]:
            continue
        for side in range(2):
            p0, p1, p2 = float(a), float(b), float(c)
            d0, d1, d2 = _dir(X, Y, a, b, c)
            if side:
                d0, d1, d2 = -d0, -d1, -d2
            g = k = 0
            while k < longest:
                if k > 0 or side == 1:
                    p0 += d0
                    p1 += d1
                    p2 += d2
                i, j, l = int(round(p0)), int(round(p1)), int(round(p2))
                if not (1 <= i < n0 - 1 and 1 <= j < n1 - 1 and 1 <= l < n2 - 1):
                    break
                w = s0 = s1 = s2 = e0 = e1 = e2 = 0.0
                for u in range(i - 1, i + 2):
                    for v in range(j - 1, j + 2):
                        for t in range(l - 1, l + 2):
                            q = float(P[u, v, t])
                            if q < low:
                                continue
                            q0, q1, q2 = _dir(X, Y, u, v, t)
                            dot = q0 * d0 + q1 * d1 + q2 * d2
                            if abs(dot) < cos:
                                continue
                            r0, r1, r2 = u - p0, v - p1, t - p2
                            al = r0 * d0 + r1 * d1 + r2 * d2
                            w += q
                            s0 += q * (r0 - al * d0)
                            s1 += q * (r1 - al * d1)
                            s2 += q * (r2 - al * d2)
                            q = q if dot > 0 else -q
                            e0 += q * q0
                            e1 += q * q1
                            e2 += q * q2
                if w > 0:
                    g = 0
                    p0 += 0.5 * s0 / w
                    p1 += 0.5 * s1 / w
                    p2 += 0.5 * s2 / w
                    m = np.sqrt(e0 * e0 + e1 * e1 + e2 * e2) + 1e-9
                    d0, d1, d2 = d0 + e0 / m, d1 + e1 / m, d2 + e2 / m
                    m = np.sqrt(d0 * d0 + d1 * d1 + d2 * d2) + 1e-9
                    d0, d1, d2 = d0 / m, d1 / m, d2 / m
                    i, j, l = int(round(p0)), int(round(p1)), int(round(p2))
                    if not (1 <= i < n0 - 1 and 1 <= j < n1 - 1 and 1 <= l < n2 - 1):
                        break
                    if k > 0 and seen[i, j, l] == 2 and P[i, j, l] >= low:
                        break
                else:
                    g += 1
                    if g > gap:
                        break
                buf[side, k, 0], buf[side, k, 1], buf[side, k, 2] = p0, p1, p2
                bg[side, k] = g
                k += 1
            while k > 0 and bg[side, k - 1] > 0:
                k -= 1
            ln[side] = k
        for side in range(2):
            for k in range(ln[side]):
                i, j, l = int(round(buf[side, k, 0])), int(round(buf[side, k, 1])), int(round(buf[side, k, 2]))
                for u in range(max(i - 1, 0), min(i + 2, n0)):
                    for v in range(max(j - 1, 0), min(j + 2, n1)):
                        for t in range(max(l - 1, 0), min(l + 2, n2)):
                            seen[u, v, t] = max(seen[u, v, t], 1)
                seen[i, j, l] = 2
        m = ln[0] + ln[1]
        if m < shortest:
            continue
        if n + m > cap:
            break
        for k in range(ln[1] - 1, -1, -1):
            out[n], fid[n] = buf[1, k], f
            n += 1
        for k in range(ln[0]):
            out[n], fid[n] = buf[0, k], f
            n += 1
        f += 1
    return out[:n], fid[:n]


def trace(P, X, Y, high=HIGH, low=LOW, gap=GAP, cos=0.8, longest=4000):
    """Points (zyx, voxels of the fibre prediction, about one apart) and the number of their fibre."""
    q = np.argwhere(P >= high).astype(np.int32)
    q = q[np.argsort(-P[tuple(q.T)].astype(np.int16), kind='stable')]
    cap = max(4 * len(q), 1000)
    return _trace(P, X, Y, q, low, gap, cos, longest, SHORTEST, cap)


def relations(Q, f, C, N, turn, axis):
    """Fibre points Q (zyx, in order along the fibres f) against the patches (C, N, turn): one node per piece.

    piece, patch, d, count: x[patch] + d = y[piece] for `count` points; along, step: y[along] - y[along - 1] = step."""
    none = dict(
        C=np.zeros((0, 3)), **{k: np.zeros(0, np.int64) for k in ('piece', 'patch', 'd', 'count', 'along', 'step')}
    )
    if not len(Q) or not len(C):
        return none
    new = np.r_[True, f[1:] != f[:-1]]
    st = np.nonzero(new)[0]
    ln = np.diff(np.r_[st, len(f)])
    e = Q[st + ln - 1] - Q[st]
    keep = np.repeat(np.abs(e[:, 0]) <= 0.7 * np.linalg.norm(e, axis=1), ln)
    if not keep.any():
        return none
    Q, f = Q[keep], f[keep]
    new = np.r_[True, f[1:] != f[:-1]]
    st = np.nonzero(new)[0]
    pos = np.arange(len(Q)) - np.repeat(st, np.diff(np.r_[st, len(Q)]))
    head = np.nonzero(pos % PIECE == 0)[0]
    piece = np.cumsum(pos % PIECE == 0) - 1
    t = axis.turn(Q).astype(np.float64)
    d = np.r_[0, wrap(np.diff(t))]
    cu = np.cumsum(d)
    T = t[head][piece] + cu - cu[head][piece]  # angle, unwrapped from the start of the piece
    N = N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    N = N * np.where(np.einsum('ij,ij->i', N[:, 1:], axis.offset(C)) < 0, -1, 1)[:, None]  # outwards
    near, i = cKDTree(C).query(Q, k=min(12, len(C)), distance_upper_bound=12.0, workers=-1)
    near, i = near.reshape(len(Q), -1), i.reshape(len(Q), -1)
    ok = np.isfinite(near)
    i = np.where(ok, i, 0)
    h = np.einsum('abc,abc->ab', Q[:, None] - C[i], N[i])
    side = np.sqrt(np.maximum(np.where(ok, near, 99.0) ** 2 - h**2, 0))
    h = np.abs(h - DEPTH)
    cost = np.where(ok & (side < SIDE) & (h < OFF), h + 0.2 * side, np.inf)
    b = cost.argmin(1)
    q = np.nonzero(np.isfinite(cost[np.arange(len(Q)), b]))[0]
    p = i[q, b[q]]
    tp = turn[p].astype(np.float64)
    k = np.rint(tp + wrap(t[q] - tp) - T[q]).astype(np.int64)
    u, n = np.unique(np.stack([piece[q], p, k], 1), axis=0, return_counts=True)
    along = np.arange(1, len(head))
    along = along[~new[head[along]]]
    e = head[along]
    size = np.bincount(piece)
    return dict(
        C=np.stack([np.bincount(piece, Q[:, x]) / size for x in range(3)], 1),
        piece=u[:, 0],
        patch=u[:, 1],
        d=u[:, 2],
        count=n,
        along=along,
        step=np.rint(T[e - 1] + d[e] - t[e]).astype(np.int64),
    )
