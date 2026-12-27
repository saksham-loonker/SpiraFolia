"""Relations between patches: continuity (same layer) and stacking (the next layer out)."""

import heapq
import math
import numpy as np
import numba as nb
from .surfels import _HALF


@nb.njit(cache=True)
def _contacts(P, M, V, rid, lab, half, off_max, cos_min):
    """One entry per laterally adjacent pair of ridge points in different patches."""
    nz, ny, nx = rid.shape
    out = np.empty((max(16, 6 * len(P)), 2), np.int32)
    m = 0
    for i in range(len(P)):
        z, y, x = V[i]
        a = lab[i]
        for k in range(len(half)):
            u, v, w = z + half[k, 0], y + half[k, 1], x + half[k, 2]
            if u < 0 or v < 0 or w < 0 or u >= nz or v >= ny or w >= nx:
                continue
            j = rid[u, v, w]
            if j < 0:
                continue
            b = lab[j]
            if a == b:
                continue
            if abs(M[i, 0] * M[j, 0] + M[i, 1] * M[j, 1] + M[i, 2] * M[j, 2]) < cos_min:
                continue
            h = abs((P[j, 0] - P[i, 0]) * M[i, 0] + (P[j, 1] - P[i, 1]) * M[i, 1] + (P[j, 2] - P[i, 2]) * M[i, 2])
            if h > off_max:
                continue
            if m == len(out):
                o2 = np.empty((2 * len(out), 2), np.int32)
                o2[:m] = out[:m]
                out = o2
            out[m, 0] = min(a, b)
            out[m, 1] = max(a, b)
            m += 1
    return out[:m]


@nb.njit(parallel=True, cache=True)
def _probe(P, M, rid, lab, idx, sg, tmin, tmax, cos_min):
    """March along +/- the normal from chosen points; the first other patch met with a similar normal."""
    n = len(idx)
    hit = np.full(n, -1, np.int32)
    dist = np.zeros(n, np.float32)
    nz, ny, nx = rid.shape
    for q in nb.prange(n):
        i = idx[q]
        s = sg[q]
        t = tmin
        while t <= tmax:
            z = int(round(P[i, 0] + s * t * M[i, 0]))
            y = int(round(P[i, 1] + s * t * M[i, 1]))
            x = int(round(P[i, 2] + s * t * M[i, 2]))
            if z < 1 or y < 1 or x < 1 or z >= nz - 1 or y >= ny - 1 or x >= nx - 1:
                break
            best = -1
            bd = 9.0
            for a in range(-1, 2):
                for b in range(-1, 2):
                    for c in range(-1, 2):
                        if abs(a) + abs(b) + abs(c) > 1:
                            continue
                        j = rid[z + a, y + b, x + c]
                        if j < 0 or lab[j] == lab[i]:
                            continue
                        d = abs(M[i, 0] * M[j, 0] + M[i, 1] * M[j, 1] + M[i, 2] * M[j, 2])
                        if d < cos_min:
                            continue
                        u = s * (
                            (P[j, 0] - P[i, 0]) * M[i, 0]
                            + (P[j, 1] - P[i, 1]) * M[i, 1]
                            + (P[j, 2] - P[i, 2]) * M[i, 2]
                        )
                        if u < tmin:
                            continue
                        r = (P[j, 0] - P[i, 0]) ** 2 + (P[j, 1] - P[i, 1]) ** 2 + (P[j, 2] - P[i, 2]) ** 2 - u * u
                        if r < bd:
                            bd = r
                            best = j
                            bu = u
            if best >= 0:
                hit[q] = best
                dist[q] = bu
                break
            t += 1.0
    return hit, dist


@nb.njit(cache=True)
def _pick(lab, m, k, seed):
    """Up to k points of every patch (reservoir sampling)."""
    out = np.full((m, k), -1, np.int64)
    seen = np.zeros(m, np.int64)
    r = seed
    for i in range(len(lab)):
        a = lab[i]
        c = seen[a]
        seen[a] += 1
        if c < k:
            out[a, c] = i
        else:
            r = (r * 1103515245 + 12345) & 0x7FFFFFFF
            j = r % (c + 1)
            if j < k:
                out[a, j] = i
    return out


def _agg(a, b, m, w, extra=None):
    key = a.astype(np.int64) * m + b
    u, inv = np.unique(key, return_inverse=True)
    W = np.bincount(inv, w, len(u))
    out = [(u // m).astype(np.int32), (u % m).astype(np.int32), W]
    if extra is not None:
        out.append(np.bincount(inv, extra * w, len(u)) / np.maximum(W, 1e-12))
    return out


CLEAR = 0.5  # cosine to the outward direction beyond which the axis alone says which side of a patch faces out


@nb.njit(cache=True)
def _orient(m, indptr, nbr, wt, order, radial):
    """Consistent normal signs: Prim-like maximum spanning growth over signed normal agreement.
    `radial` (cosine between normal and outward direction, empty if the axis is unknown) decides alone where it is beyond
    CLEAR, and competes as a prior elsewhere: one false contact at a sharp fold could otherwise turn a whole bundle inside out."""
    s = np.zeros(m, np.int8)
    if len(radial) == m:
        h = [
            (-0.9 * abs(radial[v]) - (2.0 if abs(radial[v]) > CLEAR else 0.0), (v << 1) | (1 if radial[v] > 0 else 0))
            for v in range(m)
        ]
        heapq.heapify(h)
        while h:
            _, c = heapq.heappop(h)
            v = c >> 1
            if s[v] != 0:
                continue
            s[v] = 1 if (c & 1) else -1
            for e in range(indptr[v], indptr[v + 1]):
                u = nbr[e]
                if s[u] == 0:
                    heapq.heappush(h, (-abs(wt[e]), (u << 1) | (1 if wt[e] * s[v] > 0 else 0)))
    for r in order:
        if s[r] != 0:
            continue
        s[r] = 1
        h = [(0.0, 0)]
        h.pop()
        for e in range(indptr[r], indptr[r + 1]):
            heapq.heappush(h, (-abs(wt[e]), (nbr[e] << 1) | (1 if wt[e] > 0 else 0)))
        while h:
            _, c = heapq.heappop(h)
            v = c >> 1
            if s[v] != 0:
                continue
            s[v] = 1 if (c & 1) else -1
            for e in range(indptr[v], indptr[v + 1]):
                u = nbr[e]
                if s[u] == 0:
                    g = wt[e] * s[v]
                    heapq.heappush(h, (-abs(wt[e]), (u << 1) | (1 if g > 0 else 0)))
    return s


@nb.njit(cache=True)
def _open_side(m, C, N, indptr, nbr):
    """Widest angular gap between a patch's touching neighbours, in its tangent plane, and the direction of its middle."""
    gap = np.full(m, 2 * math.pi)
    mid = np.zeros((m, 3))
    for i in range(m):
        n = N[i]
        a = np.zeros(3)
        a[np.argmin(np.abs(n))] = 1.0
        u = np.cross(n, a)
        u /= math.sqrt((u * u).sum()) + 1e-12
        v = np.cross(n, u)
        k = indptr[i + 1] - indptr[i]
        if k == 0:
            continue
        t = np.empty(k)
        for e in range(k):
            d = C[nbr[indptr[i] + e]] - C[i]
            t[e] = math.atan2((d * v).sum(), (d * u).sum())
        t = np.sort(t)
        b = t[0] + 2 * math.pi - t[k - 1]
        g = t[k - 1] + b / 2
        for e in range(k - 1):
            if t[e + 1] - t[e] > b:
                b = t[e + 1] - t[e]
                g = t[e] + b / 2
        gap[i] = b
        mid[i] = math.cos(g) * u + math.sin(g) * v
    return gap, mid


def gap_edges(s, ci, cj, reach=24.0, tol=1.5, cos_min=0.85, min_open=1.9):
    """Continuity across holes: two patches with an open side facing each other whose tangent planes agree."""
    m = s.m
    r = np.r_[ci, cj]
    o = np.argsort(r, kind='stable')
    ptr = np.r_[0, np.cumsum(np.bincount(r, minlength=m))]
    gap, mid = _open_side(m, s.C, s.N, ptr, np.r_[cj, ci][o].astype(np.int64))
    b = np.nonzero((gap > min_open) & (s.cnt >= s.cell))[0]
    from scipy.spatial import cKDTree

    pr = cKDTree(s.C[b]).query_pairs(reach, output_type='ndarray')
    i, j = b[pr[:, 0]], b[pr[:, 1]]
    D = s.C[j] - s.C[i]
    L = np.linalg.norm(D, axis=1)
    nn = np.einsum('ij,ij->i', s.N[i], s.N[j])
    g = np.sign(nn)
    off = np.abs(np.einsum('ij,ij->i', s.N[i] + g[:, None] * s.N[j], D)) / 2  # curvature cancels
    one = np.maximum(np.abs(np.einsum('ij,ij->i', s.N[i], D)), np.abs(np.einsum('ij,ij->i', s.N[j], D)))
    face = lambda a, d: (
        (gap[a] > 6.2) | (np.einsum('ij,ij->i', mid[a], d) > 0.5 * L)
    )  # the partner lies in the open side
    k = (np.abs(nn) > cos_min) & (off < 2 * tol) & (one < 0.45 * L) & (L > s.cell) & face(i, D) & face(j, -D)
    w = np.exp(-0.5 * (off[k] / tol) ** 2) * np.exp(-L[k] / reach) * np.abs(nn[k])
    return i[k], j[k], w


class Graph:
    """cont: (i, j, w, d) wants x_j - x_i = d;  stack: (i, j, w, gap) wants x_j - x_i >= 1 (j lies on i's outer side)."""


def relations(s, core=None, probes=6, tmin=3.0, tmax=40.0, cos_stack=0.6, seed=1):
    """Raw relations of one tile, in local patch ids: contact counts and stacking votes owned by core patches.

    A vote's sign says whether the patch it met lies on the + side of the probing patch's normal."""
    m = s.m
    e = _contacts(s.P, s.M, s.V, s.rid, s.lab, _HALF, 0.9, 0.7)
    ci, cj, cn = _agg(e[:, 0], e[:, 1], m, np.ones(len(e)))
    del e
    if core is not None:
        k = core[ci]
        ci, cj, cn = ci[k], cj[k], cn[k]  # the lower id owns the pair ...
    pk = _pick(s.lab, m, probes, seed)
    if core is not None:
        pk[~core] = -1
    idx = pk.ravel()[pk.ravel() >= 0]
    out = []
    for sg in (1.0, -1.0):
        h, d = _probe(s.P, s.M, s.rid, s.lab, idx, np.full(len(idx), sg, np.float32), tmin, tmax, cos_stack)
        k = h >= 0
        a, b = idx[k], h[k]
        la, lb = s.lab[a], s.lab[b]
        t = sg * np.einsum('ij,ij->i', s.M[a], s.N[la]) > 0
        i, j, n, dd = _agg(la, lb.astype(np.int64) * 2 + t, 2 * m, np.ones(len(a)), d[k])
        out.append((i, j // 2, np.where(j & 1, 1, -1), n, dd))
    return (ci, cj, cn) + tuple(np.concatenate(v) for v in zip(*out))


class Axis:
    """The scroll axis and the cut that makes the layer index a winding number.

    turn(P) is the angle around the axis in turns, in [-0.5, 0.5). Following a sheet across the cut changes its index by
    one, so that index + turn is continuous along the whole spiral. `hand` is +1 or -1, the direction of winding."""

    def __init__(self, centre, hand=1):
        self.centre, self.hand = centre, hand

    def offset(self, P):
        return P[..., 1:] - self.centre(P[..., 0])[..., 1:]

    def turn(self, P, block=1 << 22):
        P = np.asarray(P)
        if P.ndim == 2 and len(P) > block:
            return np.concatenate([self.turn(P[k : k + block]).astype(np.float32) for k in range(0, len(P), block)])
        d = self.offset(P.astype(np.float64))
        return self.hand * np.arctan2(d[..., 0], d[..., 1]) / (2 * np.pi)


def assemble(s, cont, hits, probes=6, sigma_off=1.0, w_gap=0.5, reach=24.0, axis=None, core=6.0, faces=None):
    """Weighted, oriented relation graph from raw relations over all patches. `core`: radius around the axis left alone.
    `faces(C, N)`: +1, -1 or 0 per patch, which way its normal points (fold.Field); it decides where the axis cannot."""
    m = s.m
    g = Graph()
    ci, cj, cn = cont
    hi, hj, hs, hn, hd = hits
    lo, up = np.minimum(ci, cj), np.maximum(ci, cj)
    ci, cj, cn = _agg(lo, up, m, cn)
    gi, gj, gw = gap_edges(s, ci, cj, reach) if w_gap > 0 else (np.zeros(0, int),) * 3
    ni = np.einsum('ij,ij->i', s.N[ci], s.N[cj])
    nn = np.einsum('ij,ij->i', s.N[hi], s.N[hj])
    radial = np.zeros(0)
    if axis is not None:
        out = np.c_[np.zeros(m), axis.offset(s.C)]
        rad = np.linalg.norm(out, axis=1)
        radial = np.einsum('ij,ij->i', out, s.N) / np.maximum(rad, 1e-6)
        if faces is not None:
            f = faces(s.C, s.N)
            k = (np.abs(radial) <= CLEAR) & (f != 0)
            radial[k] = f[k] * (CLEAR + 0.01)
    r = np.r_[ci, cj, hi, hj]
    c = np.r_[cj, ci, hj, hi]
    w = np.r_[ni, ni, 0.8 * nn, 0.8 * nn]
    if axis is not None:  # opposite walls face each other across the axis
        k = np.r_[np.ones(2 * len(ci), bool), np.tile(np.einsum('ij,ij->i', out[hi], out[hj]) > 0, 2)]
        r, c, w = r[k], c[k], w[k]
    od = np.argsort(r, kind='stable')
    indptr = np.r_[0, np.cumsum(np.bincount(r, minlength=m))]
    g.sign = _orient(m, indptr, c[od].astype(np.int64), w[od], np.argsort(-s.cnt, kind='stable'), radial).astype(
        np.float64
    )
    o = hs * g.sign[hi] > 0
    si, sj = np.where(o, hi, hj), np.where(o, hj, hi)
    if axis is not None:
        k = nn * g.sign[hi] * g.sign[hj] > 0
        si, sj, hn, hd = si[k], sj[k], hn[k], hd[k]
    g.si, g.sj, g.sw, g.sd = _agg(si, sj, m, hn / probes, hd)
    D = s.C[cj] - s.C[ci]
    sgn = np.sign(ni)  # shared edge length x coplanarity
    off = np.abs(np.einsum('ij,ij->i', s.N[ci] + sgn[:, None] * s.N[cj], D)) / 2
    cw = np.minimum(cn / (1.5 * s.cell), 1.5) * np.exp(-0.5 * (off / sigma_off) ** 2) * np.abs(ni)
    k = cw > 1e-3
    g.m = m
    g.ci, g.cj, g.cw = np.r_[ci[k], gi], np.r_[cj[k], gj], np.r_[cw[k], w_gap * gw]
    g.bridge = np.r_[np.zeros(k.sum(), bool), np.ones(len(gi), bool)]
    g.cd = np.zeros(len(g.ci), np.int64)
    g.sc = np.zeros(len(g.si), np.int64)
    g.axis = axis
    g.turn = np.zeros(m)
    if axis is not None:
        g.turn = axis.turn(s.C)
        jump = lambda i, j: -np.rint(g.turn[j] - g.turn[i]).astype(np.int64)
        near = lambda i, j: (
            (np.abs(((g.turn[j] - g.turn[i]) + 0.5) % 1 - 0.5) < 0.25) & (rad[i] > core) & (rad[j] > core)
        )
        k = near(g.ci, g.cj)
        g.ci, g.cj, g.cw, g.bridge = g.ci[k], g.cj[k], g.cw[k], g.bridge[k]
        g.cd = jump(g.ci, g.cj)
        k = near(g.si, g.sj)
        g.si, g.sj, g.sw, g.sd = g.si[k], g.sj[k], g.sw[k], g.sd[k]
        g.sc = jump(g.si, g.sj)
    return g


def build(s, probes=6, tmin=3.0, tmax=40.0, axis=None, w_gap=0.5, reach=24.0):
    r = relations(s, None, probes, tmin, tmax)
    return assemble(s, r[:3], r[3:], probes, w_gap=w_gap, reach=reach, axis=axis)
