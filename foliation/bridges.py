"""Guided bridging: ties across holes wider than the straight gap edges of graph.py can reach.

A walker leaves a patch on the open edge of a sheet and follows the lasagna normal field: it steps along the tangent and
corrects its direction with the local normal, whose arbitrary sign is chosen by continuity. The first patch it meets ahead is
the candidate. A walk back from there has to return to the start. Neither walk looks at any reference.
"""

import math
import numpy as np
import numba as nb
from . import io
from .graph import _open_side
from .pipeline import CELL

LASAGNA = (
    'https://vesuvius-challenge-open-data.s3.amazonaws.com/PHercParis4/representations/predictions/lasagna/'
    '20260411134726-lasagna-20260419180421-L2/PHercParis4-20260411134726-las-sd2-5b17ff6c_%s.ome.zarr'
)
SCALE, LEVEL = 4.0, '4'  # surface voxels per voxel of the normal field

STEP = 2.0  # voxels per step
LONGEST = 100.0  # walked length
SHORTEST = 12.0  # no arrival before this: the own sheet is still under the walker
RADIUS = 5.0  # sideways distance at which a patch is met
HIGHEST = 4.0  # and its largest height above or below the walker's tangent plane
COS = 0.85  # least agreement of the normals
GRID = 8


class Normals:
    """The lasagna normals (zyx, unit length, arbitrary sign) of a box of the scroll, in surface voxels."""

    def __init__(s, lo, hi, path=LASAGNA):
        a = np.floor(np.asarray(lo) / SCALE).astype(int) - 1
        b = np.ceil(np.asarray(hi) / SCALE).astype(int) + 1
        s.a = a.astype(np.float64)
        s.nx, s.ny = (np.asarray(io.Volume(path % c, LEVEL).read(a, b)) for c in ('nx', 'ny'))


@nb.njit(cache=True)
def _normal(NX, NY, q0, q1, q2, r0, r1, r2):
    """Trilinear normal at field coordinates q, every corner turned towards r. Zero where there is no data."""
    a, b, c = int(math.floor(q0)), int(math.floor(q1)), int(math.floor(q2))
    if a < 0 or b < 0 or c < 0 or a >= NX.shape[0] - 1 or b >= NX.shape[1] - 1 or c >= NX.shape[2] - 1:
        return 0.0, 0.0, 0.0
    u, v, w = q0 - a, q1 - b, q2 - c
    s0 = s1 = s2 = 0.0
    for i in range(2):
        for j in range(2):
            for k in range(2):
                ex, ey = NX[a + i, b + j, c + k], NY[a + i, b + j, c + k]
                if ex == 0 and ey == 0:
                    continue
                x, y = ex / 127.5 - 1.0, ey / 127.5 - 1.0
                z = math.sqrt(max(0.0, 1.0 - x * x - y * y))
                g = (u if i else 1 - u) * (v if j else 1 - v) * (w if k else 1 - w)
                if z * r0 + y * r1 + x * r2 < 0:
                    g = -g
                s0 += g * z
                s1 += g * y
                s2 += g * x
    m = math.sqrt(s0 * s0 + s1 * s1 + s2 * s2)
    if m < 1e-6:
        return 0.0, 0.0, 0.0
    return s0 / m, s1 / m, s2 / m


@nb.njit(cache=True)
def _step(NX, NY, origin, p, t, n, straight):
    """One midpoint step along the sheet. p, t, n change in place; False where the field ends or folds. `straight` keeps the
    direction of the start instead (a control for the measurement)."""
    if straight:
        for a in range(3):
            p[a] += STEP * t[a]
        return True
    m0, m1, m2 = _normal(
        NX,
        NY,
        (p[0] + 0.5 * STEP * t[0] + origin[0] + 0.5) / SCALE - 0.5,
        (p[1] + 0.5 * STEP * t[1] + origin[1] + 0.5) / SCALE - 0.5,
        (p[2] + 0.5 * STEP * t[2] + origin[2] + 0.5) / SCALE - 0.5,
        n[0],
        n[1],
        n[2],
    )
    if m0 == 0 and m1 == 0 and m2 == 0:
        return False
    d = t[0] * m0 + t[1] * m1 + t[2] * m2
    u0, u1, u2 = t[0] - d * m0, t[1] - d * m1, t[2] - d * m2
    l = math.sqrt(u0 * u0 + u1 * u1 + u2 * u2)
    if l < 0.5:
        return False
    t[0], t[1], t[2] = u0 / l, u1 / l, u2 / l
    n[0], n[1], n[2] = m0, m1, m2
    for a in range(3):
        p[a] += STEP * t[a]
    return True


@nb.njit(cache=True)
def _ring(i, ptr, nbr, mark, stamp, out):
    """i and its neighbours up to two contacts away."""
    out[0] = i
    mark[i] = stamp
    n = 1
    lo = 0
    for _ in range(2):
        hi = n
        for q in range(lo, hi):
            v = out[q]
            for e in range(ptr[v], ptr[v + 1]):
                u = nbr[e]
                if mark[u] != stamp and n < len(out):
                    mark[u] = stamp
                    out[n] = u
                    n += 1
        lo = hi
    return n


@nb.njit(parallel=True, cache=True)
def _walks(start, C, N, ok, mid, ptr, nbr, NX, NY, origin, cells, at, dims, lo, chunks, straight):
    n = len(start)
    hit = np.full(n, -1, np.int64)
    R = np.zeros((n, 8))  # walked length, height, height back, sideways back, cosine, tangent at arrival (3)
    per = (n + chunks - 1) // chunks
    for c in nb.prange(chunks):
        mark = np.full(len(C), -1, np.int64)
        ring = np.empty(128, np.int64)
        for w in range(c * per, min(n, (c + 1) * per)):
            i = start[w]
            p, t, m = C[i].copy(), mid[i].copy(), N[i].copy()
            _ring(i, ptr, nbr, mark, w, ring)
            s = 0.0
            while s < LONGEST:
                if not _step(NX, NY, origin, p, t, m, straight):
                    break
                s += STEP
                if s < SHORTEST:
                    continue
                best, bd, bh, bf = -1, RADIUS * RADIUS, 0.0, 0.0
                c0 = int((p[0] - lo[0]) // GRID)
                c1 = int((p[1] - lo[1]) // GRID)
                c2 = int((p[2] - lo[2]) // GRID)
                for u in range(max(c0 - 1, 0), min(c0 + 2, dims[0])):
                    for v in range(max(c1 - 1, 0), min(c1 + 2, dims[1])):
                        for q in range(max(c2 - 1, 0), min(c2 + 2, dims[2])):
                            key = (u * dims[1] + v) * dims[2] + q
                            for e in range(at[key], at[key + 1]):
                                j = cells[e]
                                if mark[j] == w or not ok[j]:
                                    continue
                                d0, d1, d2 = C[j, 0] - p[0], C[j, 1] - p[1], C[j, 2] - p[2]
                                h = d0 * m[0] + d1 * m[1] + d2 * m[2]
                                if abs(h) > HIGHEST:
                                    continue
                                if abs(N[j, 0] * m[0] + N[j, 1] * m[1] + N[j, 2] * m[2]) < COS:
                                    continue
                                f = d0 * t[0] + d1 * t[1] + d2 * t[2]
                                r = d0 * d0 + d1 * d1 + d2 * d2 - h * h
                                if r < bd and f > -STEP:
                                    best, bd, bh, bf = j, r, abs(h), f
                if best >= 0:
                    hit[w] = best
                    R[w, 0] = s + bf
                    R[w, 1] = bh
                    R[w, 4] = abs(N[best, 0] * m[0] + N[best, 1] * m[1] + N[best, 2] * m[2])
                    R[w, 5:8] = t
                    break
            j = hit[w]
            if j < 0:
                continue
            # and back: from there, against the direction of arrival, to the closest approach of the start
            d = R[w, 5] * N[j, 0] + R[w, 6] * N[j, 1] + R[w, 7] * N[j, 2]
            back = np.array([-(R[w, 5] - d * N[j, 0]), -(R[w, 6] - d * N[j, 1]), -(R[w, 7] - d * N[j, 2])])
            back /= math.sqrt((back * back).sum()) + 1e-12
            p = C[j].copy()
            m2 = N[j].copy()
            if (m2 * m).sum() < 0:
                m2 = -m2
            near, height, side = 1e30, 1e9, 1e9
            s = 0.0
            while s < R[w, 0] + 16:
                if not _step(NX, NY, origin, p, back, m2, straight):
                    break
                s += STEP
                d0, d1, d2 = C[i, 0] - p[0], C[i, 1] - p[1], C[i, 2] - p[2]
                r = d0 * d0 + d1 * d1 + d2 * d2
                if r < near:
                    near = r
                    h = d0 * m2[0] + d1 * m2[1] + d2 * m2[2]
                    height, side = abs(h), math.sqrt(max(r - h * h, 0.0))
            R[w, 2], R[w, 3] = height, side
    return hit, R


@nb.njit(cache=True)
def _stacked(I, J, ptr, nbr, sptr, snbr, m):
    """Whether any patch within two contacts of I is stacked on any within two contacts of J."""
    out = np.zeros(len(I), np.bool_)
    mark = np.full(m, -1, np.int64)
    other = np.full(m, -1, np.int64)
    a, b = np.empty(128, np.int64), np.empty(128, np.int64)
    for k in range(len(I)):
        nj = _ring(J[k], ptr, nbr, other, k, b)
        ni = _ring(I[k], ptr, nbr, mark, k, a)
        for q in range(ni):
            v = a[q]
            for e in range(sptr[v], sptr[v + 1]):
                if other[snbr[e]] == k:
                    out[k] = True
    return out


def _csr(i, j, m):
    r, c = np.r_[i, j], np.r_[j, i]
    o = np.argsort(r, kind='stable')
    return np.r_[0, np.cumsum(np.bincount(r, minlength=m))].astype(np.int64), c[o].astype(np.int64)


def pitch_map(C, si, sd, size=64):
    """Local distance from one wrap to the next at every patch: median probe distance of the stackings in its cell."""
    q = (C // size).astype(np.int64)
    q -= q.min(0)
    key = (q[:, 0] << 40) | (q[:, 1] << 20) | q[:, 2]
    k = key[si]
    o = np.lexsort((sd, k))
    u, first, n = np.unique(k[o], return_index=True, return_counts=True)
    med = sd[o][first + n // 2]
    at = np.minimum(np.searchsorted(u, key), len(u) - 1)
    return np.where((u[at] == key) & (n[at] >= 8), med[at], np.median(sd))


def walk(C, N, cnt, cell, contacts, stacks, field, origin, start=None, straight=False):
    """Candidate bridges from the open edges of the patches.

    C, N, cnt: patches in region coordinates; contacts, stacks: (i, j) resp. (si, sj, probe distance); field: Normals in
    scroll coordinates; origin: of the region; start: walk only from these patches. Returns a dict of arrays per candidate."""
    m = len(C)
    C = np.ascontiguousarray(C, np.float64)
    N = np.ascontiguousarray(N, np.float64)
    N = N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    ptr, nbr = _csr(contacts[0], contacts[1], m)
    gap, mid = _open_side(m, C, N, ptr, nbr)
    ok = cnt >= cell
    s = np.nonzero((gap > 1.9) & (gap < 6.2) & ok)[0]
    if start is not None:
        s = s[start[s]]
    lo = np.floor(C.min(0) - 1)
    q = ((C - lo) // GRID).astype(np.int64)
    dims = q.max(0) + 2
    key = (q[:, 0] * dims[1] + q[:, 1]) * dims[2] + q[:, 2]
    cells = np.argsort(key, kind='stable')
    at = np.r_[0, np.cumsum(np.bincount(key, minlength=int(np.prod(dims))))].astype(np.int64)
    del q, key
    hit, R = _walks(
        s.astype(np.int64),
        C,
        N,
        ok,
        mid,
        ptr,
        nbr,
        field.nx,
        field.ny,
        np.asarray(origin, np.float64) - field.a * SCALE,
        cells,
        at,
        dims,
        lo,
        64,
        straight,
    )
    k = hit >= 0
    i, j, R = s[k], hit[k], R[k]
    D = C[j] - C[i]
    L = np.linalg.norm(D, axis=1)
    facing = (gap[j] > 6.2) | (np.einsum('ij,ij->i', mid[j], D) < -0.5 * L)
    si, sj, sd = stacks
    sptr, snbr = _csr(si, sj, m)
    pitch = pitch_map(C, si, sd)
    return dict(
        i=i,
        j=j,
        chord=L,
        length=R[:, 0],
        off=R[:, 1],
        off_back=R[:, 2],
        side_back=R[:, 3],
        cos=R[:, 4],
        facing=facing,
        stacked=_stacked(i, j, ptr, nbr, sptr, snbr, m),
        pitch=np.minimum(pitch[i], pitch[j]),
        walked=np.full(1, len(s)),
    )


FAR = 24.0  # shorter ties are left to the straight gap edges


def settings(text):
    """"height,weight,length,shortest": largest height in local pitches, weight of a tie, its decay length, shortest chord."""
    d = [0.2, 0.5, 50.0, FAR]
    q = [float(v) for v in text.split(',') if v.strip()]
    if len(q) > 1 or (q and q[0] != 1):
        d[: len(q)] = q
    return tuple(d)


def relations(s, k, field_of, how):
    """Bridges that start in slab k of a Scroll, as continuity relations in the layout of the relations files."""
    height, weight, decay, shortest = how
    reach = LONGEST + 16
    z0, z1 = s.slab * k, min(s.slab * (k + 1), s.shape[0])
    ks = [j for j in (k - 1, k, k + 1) if 0 <= j < s.n]
    new, C, N, cnt, turn, slab, idx = {}, [], [], [], [], [], []
    m = 0
    for j in ks:
        p, r = s.load('patches', j), s.load('relations', j)
        c = p['C'].astype(np.float64)
        u = np.nonzero((c[:, 0] >= z0 - reach) & (c[:, 0] < z1 + reach))[0]
        new[j] = np.full(len(c), -1, np.int64)
        new[j][u] = m + np.arange(len(u))
        m += len(u)
        C.append(c[u])
        N.append(p['N'][u].astype(np.float64))
        cnt.append(p['cnt'][u])
        turn.append(r['turn'][u].astype(np.float64))
        slab.append(np.full(len(u), j))
        idx.append(u)
    C, N, cnt, turn, slab, idx = (np.concatenate(v) for v in (C, N, cnt, turn, slab, idx))
    pairs = {'c': ([], []), 's': ([], [], [])}
    for j in ks:
        r = s.load('relations', j)
        for e, out in pairs.items():
            ends = []
            for q in 'ij':
                i, step = r[e + q], r[e + q + 'k']
                a = np.full(len(i), -1, np.int64)
                for t in (-1, 0, 1):
                    if j + t in new:
                        a[step == t] = new[j + t][i[step == t]]
                ends.append(a)
            u = (ends[0] >= 0) & (ends[1] >= 0)
            if e == 'c':
                u &= ~r['bridge']
            out[0].append(ends[0][u])
            out[1].append(ends[1][u])
            if e == 's':
                out[2].append(r['sd'][u].astype(np.float64))
    contacts, stacks = (tuple(np.concatenate(v) for v in pairs[e]) for e in 'cs')
    b = walk(C, N, cnt, CELL, contacts, stacks, field_of(z0 - reach, z1 + reach), s.origin, slab == k)
    walked = int(b.pop('walked')[0])
    i, j = b['i'], b['j']
    off = np.maximum(b['off'], b['off_back'])
    dt = turn[j] - turn[i]
    rad = np.linalg.norm(s.axis.offset(C), axis=1)
    g = (
        (b['side_back'] < 6)
        & (b['off_back'] < 4)
        & (off < height * b['pitch'])
        & b['facing']
        & ~b['stacked']
        & (b['chord'] >= shortest)
        & (np.abs((dt + 0.5) % 1 - 0.5) < 0.25)
        & (rad[i] > 6)
        & (rad[j] > 6)
    )
    i, j, off, dt = i[g], j[g], off[g], dt[g]
    w = weight * np.exp(-b['chord'][g] / decay) * b['cos'][g] * np.exp(-0.5 * (off / (height * b['pitch'][g])) ** 2)
    # a tie found from both ends counts once
    o = np.lexsort((-w, np.maximum(i, j), np.minimum(i, j)))
    a, c = np.minimum(i, j)[o], np.maximum(i, j)[o]
    o = o[np.r_[True, (np.diff(a) != 0) | (np.diff(c) != 0)]] if len(o) else o
    i, j, w, dt = i[o], j[o], w[o], dt[o]
    return dict(
        ci=idx[i].astype(np.int32),
        cj=idx[j].astype(np.int32),
        cik=(slab[i] - k).astype(np.int8),
        cjk=(slab[j] - k).astype(np.int8),
        cw=w.astype(np.float32),
        cd=(-np.rint(dt)).astype(np.int8),
        walked=walked,
        arrivals=len(b['i']),
    )
