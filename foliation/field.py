"""Layer indices -> a continuous layer field -> its integer level sets, i.e. the sheets.

Two level sets of one single-valued function cannot touch, cross or merge. Where the prediction has a hole, the field
is still pinned by the wraps on either side, so the missing piece of a sheet appears at the depth its neighbours imply.
"""

import numpy as np
import numba as nb


@nb.njit(cache=True)
def _splat(P, val, w, h, num, den):
    nz, ny, nx = num.shape
    for i in range(len(P)):
        a, b, c = P[i, 0] / h, P[i, 1] / h, P[i, 2] / h
        if a < 0 or b < 0 or c < 0:
            continue
        z, y, x = int(a), int(b), int(c)
        u, v, t = a - z, b - y, c - x
        for dz in range(2):
            for dy in range(2):
                for dx in range(2):
                    p, q, r = z + dz, y + dy, x + dx
                    if p >= nz or q >= ny or r >= nx:
                        continue
                    k = w[i] * (u if dz else 1 - u) * (v if dy else 1 - v) * (t if dx else 1 - t)
                    num[p, q, r] += k * val[i]
                    den[p, q, r] += k


@nb.njit(parallel=True, fastmath=True, cache=True)
def _sor(f, num, den, w, iters):
    nz, ny, nx = f.shape
    for it in range(iters):
        for col in range(2):
            for z in nb.prange(nz):
                for y in range(ny):
                    for x in range((z + y + col) & 1, nx, 2):
                        s = np.float32(0)
                        n = np.float32(0)
                        if z > 0:
                            s += f[z - 1, y, x]
                            n += 1
                        if z < nz - 1:
                            s += f[z + 1, y, x]
                            n += 1
                        if y > 0:
                            s += f[z, y - 1, x]
                            n += 1
                        if y < ny - 1:
                            s += f[z, y + 1, x]
                            n += 1
                        if x > 0:
                            s += f[z, y, x - 1]
                            n += 1
                        if x < nx - 1:
                            s += f[z, y, x + 1]
                            n += 1
                        f[z, y, x] += w * ((s + num[z, y, x]) / (n + den[z, y, x]) - f[z, y, x])


def winding(s, g, x, ok):
    """Layer index plus turn of the ridge points in use: continuous along a spiral. Equal to the index without an axis."""
    l = s.lab[ok]
    if g.axis is None:
        return x[l].astype(np.float32)
    t = g.turn.astype(np.float32)[l]
    return ((g.axis.turn(s.P[ok]) - t + 0.5) % 1 - 0.5 + t + x[l].astype(np.float32)).astype(np.float32)


def ghosts(s, g, x, ok, val):
    """Where a patch has no neighbour on one side the field would level off and never cross that patch's own integer.
    Half a wrap further out it is therefore told to keep rising (or falling). `ok` selects the ridge points in use, `val` is their winding."""
    k = x[g.sj] - x[g.si] == 1
    pitch = float(np.median(np.repeat(g.sd[k], np.maximum(np.rint(4 * g.sw[k]).astype(int), 1)))) if k.any() else 10.0
    k = x[g.sj] > x[g.si]
    up = np.zeros(s.m, bool)
    dn = np.zeros(s.m, bool)
    up[g.si[k]] = True
    dn[g.sj[k]] = True
    P, lab = s.P[ok], s.lab[ok]
    out = []
    for has, d in ((up, 1.0), (dn, -1.0)):
        i = np.nonzero(~has[lab])[0]
        l = lab[i]
        out.append(
            ((P[i] + (d * pitch / 2) * (s.N[l] * g.sign[l][:, None])).astype(np.float32), val[i] + np.float32(d / 2))
        )
    return np.concatenate([o[0] for o in out]), np.concatenate([o[1] for o in out])


@nb.njit(parallel=True, cache=True)
def _inside(P, lo, hi, parts=64):
    """Indices of the points in the box lo <= p < hi, in order."""
    n = len(P)
    c = np.zeros(parts + 1, np.int64)
    s = np.arange(parts + 1) * n // parts
    hit = lambda i: lo[0] <= P[i, 0] < hi[0] and lo[1] <= P[i, 1] < hi[1] and lo[2] <= P[i, 2] < hi[2]
    for t in nb.prange(parts):
        for i in range(s[t], s[t + 1]):
            c[t + 1] += hit(i)
    c = np.cumsum(c)
    out = np.empty(c[-1], np.int64)
    for t in nb.prange(parts):
        k = c[t]
        for i in range(s[t], s[t + 1]):
            if hit(i):
                out[k] = i
                k += 1
    return out


def _level(P, val, sh, hh, f, omega, iters, stiffness=6.0):
    """One resolution level: pin the nodes near points, relax the rest starting from f."""
    num = np.zeros(sh, np.float32)
    den = np.zeros(sh, np.float32)
    _splat(P, val, np.ones(len(P), np.float32), hh, num, den)
    m = den > 0
    s = stiffness * np.minimum(den[m] / (0.25 * hh * hh / 4), 1.0) / den[m]  # saturate: one point already pins a node
    num[m] *= s
    den[m] *= s
    _sor(f, num, den, np.float32(omega), iters)
    return f


def _refine(f, sh, start=(0, 0, 0)):
    """Linear interpolation to half the spacing; `start`, `sh`: the wanted box in nodes of the fine grid."""
    for ax in range(3):
        i = np.minimum((np.arange(sh[ax]) + start[ax]) / 2.0, f.shape[ax] - 1)
        lo = np.floor(i).astype(int)
        hi = np.minimum(lo + 1, f.shape[ax] - 1)
        t = (i - lo).astype(np.float32).reshape([-1 if a == ax else 1 for a in range(3)])
        f = np.take(f, lo, ax) * (1 - t) + np.take(f, hi, ax) * t
    return np.ascontiguousarray(f, np.float32)


class Field:
    """Membrane through labelled points (val: winding), coarse to fine; the coarse solution is the start of the next level.

    The coarse levels are solved at once. The finest is relaxed on demand for any box of nodes: `halo` (voxels) is wide enough
    that boxes agree where they meet, so a large field never has to exist as a whole."""

    def __init__(s, P, val, shape, h=2.0, iters=(200, 60, 60, 40), halo=64):
        s.P, s.val, s.h, s.last, s.halo = P, val.astype(np.float32), h, iters[-1], halo
        f = None
        node = lambda hh: tuple(int(np.ceil(n / hh)) + 1 for n in shape)
        s.shape = node(h)
        for k, it in zip(range(len(iters) - 1, 0, -1), iters):
            hh = h * 2**k
            f = np.full(node(hh), s.val.mean(), np.float32) if f is None else _refine(f, node(hh))
            f = _level(P, s.val, f.shape, hh, f, 1.8 if k == len(iters) - 1 else 1.6, it)
        s.f = f

    def box(s, lo, hi):
        """Nodes lo .. hi of the finest level."""
        e = int(s.halo / s.h) // 2 * 2
        a = np.maximum((np.asarray(lo) // 2) * 2 - e, 0)
        b = np.minimum(np.asarray(hi) + e, s.shape)  # even offsets keep the red-black order
        k = _inside(s.P, a * float(s.h), b * float(s.h))
        g = _level(
            s.P[k] - (a * s.h).astype(np.float32), s.val[k], tuple(b - a), s.h, _refine(s.f, b - a, a), 1.6, s.last
        )  # points up to one node past a box still pin its last nodes, as ghosts just outside the volume do
        return g[tuple(slice(u - w, v - w) for u, v, w in zip(lo, hi, a))]


def layer_field(P, val, shape, h=2.0, iters=(200, 60, 60, 40), tile=None, halo=64):
    """The whole field as one array; with `tile` (voxels) the finest level is relaxed box by box."""
    s = Field(P, val, shape, h, iters, halo)
    n = max(s.shape) if tile is None or max(shape) <= tile else int(tile / h) // 2 * 2
    out = np.empty(s.shape, np.float32)
    if n >= max(s.shape):
        return s.box((0, 0, 0), s.shape)
    for box in np.ndindex(*(int(np.ceil(k / n)) for k in s.shape)):
        lo = np.array(box) * n
        hi = np.minimum(lo + n, s.shape)
        out[tuple(slice(u, v) for u, v in zip(lo, hi))] = s.box(lo, hi)
    return out


@nb.njit(cache=True)
def _count(f, t, lo, off):
    nz, ny, nx = f.shape
    n = 0
    for z in range(nz - 1):
        for y in range(ny - 1):
            for x in range(nx - 1):
                a = 1e30
                b = -1e30
                for k in range(8):
                    p, q, r = z + (k >> 2), y + ((k >> 1) & 1), x + (k & 1)
                    v = f[p, q, r] + np.rint(t[p, q, r] - t[z, y, x])  # every cell counts from its own corner
                    a = min(a, v)
                    b = max(b, v)
                l = int(np.floor(a)) + 1
                c = int(np.floor(b)) - l + 1  # integers k with a < k <= b
                lo[z, y, x] = l
                off[z, y, x] = n
                if c > 0:
                    n += c
    return n


@nb.njit(cache=True)
def _vertices(f, t, lo, off, n, h):
    nz, ny, nx = f.shape
    V = np.empty((n, 3), np.float32)
    L = np.empty(n, np.int32)
    F = np.empty(n, np.float32)
    for z in range(nz - 1):
        for y in range(ny - 1):
            for x in range(nx - 1):
                o = off[z, y, x]
                t0 = t[z, y, x]
                e = (
                    off[z, y, x + 1]
                    if x < nx - 2
                    else (off[z, y + 1, 0] if y < ny - 2 else (off[z + 1, 0, 0] if z < nz - 2 else n))
                )
                for i in range(e - o):
                    k = lo[z, y, x] + i
                    sz = sy = sx = 0.0
                    c = 0
                    for ax in range(3):
                        for p in range(2):
                            for q in range(2):
                                a = (0, p, q) if ax == 0 else ((p, 0, q) if ax == 1 else (p, q, 0))
                                b = (1, p, q) if ax == 0 else ((p, 1, q) if ax == 1 else (p, q, 1))
                                u = f[z + a[0], y + a[1], x + a[2]] + np.rint(t[z + a[0], y + a[1], x + a[2]] - t0)
                                v = f[z + b[0], y + b[1], x + b[2]] + np.rint(t[z + b[0], y + b[1], x + b[2]] - t0)
                                if (u < k) != (v < k):
                                    w = (k - u) / (v - u)
                                    c += 1
                                    sz += z + a[0] + w * (b[0] - a[0])
                                    sy += y + a[1] + w * (b[1] - a[1])
                                    sx += x + a[2] + w * (b[2] - a[2])
                    V[o + i, 0] = h * sz / c
                    V[o + i, 1] = h * sy / c
                    V[o + i, 2] = h * sx / c
                    L[o + i] = k
                    F[o + i] = t0
    return V, L, F


@nb.njit(cache=True)
def _quads(f, t, lo, off, keep):
    """One quad per grid edge and level crossed; consistently oriented towards increasing index."""
    nz, ny, nx = f.shape
    out = np.empty((1 << 20, 4), np.int32)
    m = 0
    D = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    n = len(keep)
    for z in range(nz - 1):
        for y in range(ny - 1):
            for x in range(nx - 1):
                for ax in range(3):
                    if (ax != 0 and z == 0) or (ax != 1 and y == 0) or (ax != 2 and x == 0):
                        continue
                    t0 = t[z, y, x]
                    p, q, r = z + D[ax][0], y + D[ax][1], x + D[ax][2]
                    u = f[z, y, x]
                    v = f[p, q, r] + np.rint(t[p, q, r] - t0)
                    a, b = min(u, v), max(u, v)
                    for k in range(int(np.floor(a)) + 1, int(np.floor(b)) + 1):
                        e1 = D[(ax + 1) % 3]
                        e2 = D[(ax + 2) % 3]
                        c0 = (z, y, x)
                        c1 = (z - e1[0], y - e1[1], x - e1[2])
                        c3 = (z - e2[0], y - e2[1], x - e2[2])
                        c2 = (c1[0] - e2[0], c1[1] - e2[1], c1[2] - e2[2])
                        i0 = off[c0] + k - lo[c0]
                        i1 = off[c1] + k + int(np.rint(t0 - t[c1])) - lo[c1]
                        i2 = off[c2] + k + int(np.rint(t0 - t[c2])) - lo[c2]
                        i3 = off[c3] + k + int(np.rint(t0 - t[c3])) - lo[c3]
                        if (
                            min(i1, i2, i3) < 0
                            or max(i1, i2, i3) >= n
                            or not (keep[i0] and keep[i1] and keep[i2] and keep[i3])
                        ):
                            continue
                        if m == len(out):
                            o2 = np.empty((2 * len(out), 4), np.int32)
                            o2[:m] = out[:m]
                            out = o2
                        if v > u:
                            out[m, 0] = i0
                            out[m, 1] = i1
                            out[m, 2] = i2
                            out[m, 3] = i3
                        else:
                            out[m, 0] = i0
                            out[m, 1] = i3
                            out[m, 2] = i2
                            out[m, 3] = i1
                        m += 1
    return out[:m].copy()


def _box(f, h, a, axis, core):
    """Level sets of the sub-box of nodes starting at a. Returns vertices, index, winding, quads and a key per vertex' cell."""
    sh = tuple(s - 1 for s in f.shape)
    lo = np.empty(sh, np.int32)
    off = np.empty(sh, np.int64)
    a = np.asarray(a)
    if axis is None:
        t = np.zeros(f.shape, np.float32)
    else:
        t = np.empty(f.shape, np.float32)
        g = np.stack(
            np.meshgrid((np.arange(f.shape[1]) + a[1]) * h, (np.arange(f.shape[2]) + a[2]) * h, indexing='ij'), -1
        )
        for z in range(f.shape[0]):
            t[z] = axis.turn(np.concatenate([np.full(g.shape[:2] + (1,), (z + a[0]) * h), g], -1))
        f = np.round((f - t) * 4096) / 4096  # exact under whole-turn shifts
    f = np.ascontiguousarray(f, np.float32)
    n = _count(f, t, lo, off)
    V, L, F = _vertices(f, t, lo, off, n, h)
    V += (a * h).astype(np.float32)
    keep = np.ones(n, bool)
    W = L.astype(np.float32)
    if axis is not None:
        keep = np.linalg.norm(axis.offset(V.astype(np.float64)), axis=1) > max(core, 3 * h)
        W = (L + F + (axis.turn(V) - F + 0.5) % 1 - 0.5).astype(np.float32)
    return V, L, W, _quads(f, t, lo, off, keep), np.repeat(np.arange(off.size), np.diff(np.r_[off.ravel(), n]))


def owned(f, h, a, lo, axis=None, core=6.0):
    """Level sets in the cells from `lo` on of the box of nodes that starts at `a` (one cell lower). Also the cell of every vertex."""
    V, L, W, Q, c = _box(f, h, a, axis, core)
    c = np.stack(np.unravel_index(c, tuple(n - 1 for n in f.shape)), 1) + a
    Q = Q[(c[Q[:, 0]] >= lo).all(1)]
    u = np.zeros(len(V), bool)
    u[Q.ravel()] = True
    m = np.cumsum(u) - 1
    return V[u], L[u], W[u], m[Q], c[u]


def level_sets(f, h, axis=None, core=6.0, tile=None, visit=None):
    """Surface nets for every integer level at once.

    With an axis the level is index = winding - turn, which jumps by one across the cut; every grid cell counts in the
    branch of its own corner, and quads that straddle the cut translate between branches. Returns vertices, index
    (branch of the vertex' cell), winding, quads. With `tile` (voxels) the grid is processed box by box; a cell's vertices
    are the same whichever box computes them, so the pieces join exactly. `visit(V, W, lo, hi)` may return one more
    array per vertex (computed box by box); it is appended to the result."""
    sh = f.shape
    n = int(tile / h) if tile else max(sh)
    parts = []
    base = 0
    seam = [np.zeros(0, np.int64)] * 2
    big = np.array(sh, np.int64)
    for box in np.ndindex(*(int(np.ceil((k - 1) / n)) for k in sh)):
        lo = np.array(box) * n
        hi = np.minimum(lo + n, big - 1)
        a = np.maximum(lo - 1, 0)
        b = hi + 1
        V, L, W, Q, c = owned(f[tuple(slice(u, v) for u, v in zip(a, b))], h, a, lo, axis, core)
        key = (((c[:, 0] * big[1] + c[:, 1]) * big[2] + c[:, 2]) << 12) + L + 2048
        edge = ((c == a) | (c == hi - 1)).any(1)
        parts.append([V, L, W, (Q + base).astype(np.int32)] + ([visit(V, W, a * h, b * h)] if visit else []))
        seam[0] = np.r_[seam[0], key[edge]]
        seam[1] = np.r_[seam[1], np.nonzero(edge)[0] + base]
        base += len(key)
    del f
    out = []
    for q in range(len(parts[0])):
        out.append(np.concatenate([p[q] for p in parts]))
        [p.__setitem__(q, None) for p in parts]  # free each piece as it is merged
    if len(parts) > 1:  # give the vertices shared by several boxes one number
        o = np.argsort(seam[0], kind='stable')
        k, i = seam[0][o], seam[1][o]
        first = np.r_[True, k[1:] != k[:-1]]
        to = np.arange(base, dtype=np.int32)
        to[i] = i[first][np.cumsum(first) - 1]
        one = to == np.arange(base, dtype=np.int32)
        to = (np.cumsum(one, dtype=np.int32) - 1)[to]
        for q in range(len(out)):
            out[q] = out[q][one] if q != 3 else out[q]
        for q in range(0, len(out[3]), 1 << 22):
            out[3][q : q + (1 << 22)] = to[out[3][q : q + (1 << 22)]]
    return tuple(out)
