"""Surface prediction -> oriented ridge points -> small surface patches (the graph's nodes)."""

import math
import numpy as np
import numba as nb


def _kernel(sigma):
    r = max(1, int(math.ceil(3.0 * sigma)))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    return (k / k.sum()).astype(np.float32)


@nb.njit(parallel=True, fastmath=True, cache=True)
def _blur_z(a, k, out):
    r = len(k) // 2
    nz, ny, nx = a.shape
    for y in nb.prange(ny):
        for z in range(nz):
            for x in range(nx):
                out[z, y, x] = 0.0
            for t in range(-r, r + 1):
                q = min(max(z + t, 0), nz - 1)
                w = k[t + r]
                for x in range(nx):
                    out[z, y, x] += w * a[q, y, x]


@nb.njit(parallel=True, fastmath=True, cache=True)
def _blur_yx(a, k, out):
    r = len(k) // 2
    nz, ny, nx = a.shape
    for z in nb.prange(nz):
        tmp = np.zeros((ny, nx), np.float32)
        for y in range(ny):
            for t in range(-r, r + 1):
                q = min(max(y + t, 0), ny - 1)
                w = k[t + r]
                for x in range(nx):
                    tmp[y, x] += w * a[z, q, x]
        for y in range(ny):
            for x in range(nx):
                s = np.float32(0)
                for t in range(-r, r + 1):
                    s += k[t + r] * tmp[y, min(max(x + t, 0), nx - 1)]
                out[z, y, x] = s


def blur(a, sigma):
    k = _kernel(sigma)
    t = np.empty(a.shape, np.float32)
    o = np.empty(a.shape, np.float32)
    _blur_z(a, k, t)
    _blur_yx(t, k, o)
    return o


@nb.njit(parallel=True, fastmath=True, cache=True)
def _tensor_half(g, J):
    """Gradient outer products accumulated on a half-resolution grid."""
    nz, ny, nx = g.shape
    for Z in nb.prange(J.shape[1]):
        for z in range(2 * Z, min(2 * Z + 2, nz)):
            za, zb = max(z - 1, 0), min(z + 1, nz - 1)
            for y in range(ny):
                ya, yb = max(y - 1, 0), min(y + 1, ny - 1)
                for x in range(nx):
                    gz = g[zb, y, x] - g[za, y, x]
                    gy = g[z, yb, x] - g[z, ya, x]
                    gx = g[z, y, min(x + 1, nx - 1)] - g[z, y, max(x - 1, 0)]
                    Y, X = y >> 1, x >> 1
                    J[0, Z, Y, X] += gz * gz
                    J[1, Z, Y, X] += gy * gy
                    J[2, Z, Y, X] += gx * gx
                    J[3, Z, Y, X] += gz * gy
                    J[4, Z, Y, X] += gz * gx
                    J[5, Z, Y, X] += gy * gx


@nb.njit(fastmath=True, cache=True)
def _top_eig(a, b, c, d, e, f):
    """Unit eigenvector of the largest eigenvalue of [[a,d,e],[d,b,f],[e,f,c]] and its dominance in [0,1]."""
    a, b, c, d, e, f = float(a), float(b), float(c), float(d), float(e), float(f)
    q = (a + b + c) / 3.0
    p1 = d * d + e * e + f * f
    p2 = (a - q) ** 2 + (b - q) ** 2 + (c - q) ** 2 + 2.0 * p1
    if p2 < 1e-20:
        return 1.0, 0.0, 0.0, 0.0
    p = math.sqrt(p2 / 6.0)
    A, B, C, D, E, F = (a - q) / p, (b - q) / p, (c - q) / p, d / p, e / p, f / p
    r = 0.5 * (A * (B * C - F * F) - D * (D * C - F * E) + E * (D * F - B * E))
    r = min(1.0, max(-1.0, r))
    phi = math.acos(r) / 3.0
    l1 = q + 2 * p * math.cos(phi)
    l3 = q + 2 * p * math.cos(phi + 2.0943951023931953)
    l2 = 3 * q - l1 - l3
    # cross products of the rows of (A - l1 I); the longest is the best conditioned
    aa, bb, cc = a - l1, b - l1, c - l1
    x0, y0, z0 = d * f - e * bb, e * d - aa * f, aa * bb - d * d
    x1, y1, z1 = d * cc - e * f, e * e - aa * cc, aa * f - d * e
    x2, y2, z2 = bb * cc - f * f, f * e - d * cc, d * f - bb * e
    n0 = x0 * x0 + y0 * y0 + z0 * z0
    n1 = x1 * x1 + y1 * y1 + z1 * z1
    n2 = x2 * x2 + y2 * y2 + z2 * z2
    bx, by, bz, bn = x0, y0, z0, n0
    if n1 > bn:
        bx, by, bz, bn = x1, y1, z1, n1
    if n2 > bn:
        bx, by, bz, bn = x2, y2, z2, n2
    if bn <= 0:
        return 1.0, 0.0, 0.0, 0.0
    s = 1.0 / math.sqrt(bn)
    return bx * s, by * s, bz * s, (l1 - l2) / (l1 + 1e-20)


@nb.njit(parallel=True, fastmath=True, cache=True)
def _normals_half(J, floor, N, Q):
    for z in nb.prange(J.shape[1]):
        for y in range(J.shape[2]):
            for x in range(J.shape[3]):
                if J[0, z, y, x] + J[1, z, y, x] + J[2, z, y, x] < floor:
                    continue
                a, b, c, q = _top_eig(
                    J[0, z, y, x], J[1, z, y, x], J[2, z, y, x], J[3, z, y, x], J[4, z, y, x], J[5, z, y, x]
                )
                N[z, y, x, 0] = a
                N[z, y, x, 1] = b
                N[z, y, x, 2] = c
                Q[z, y, x] = q


@nb.njit(fastmath=True, cache=True)
def _tri(g, z, y, x):
    nz, ny, nx = g.shape
    z = min(max(z, 0.0), nz - 1.001)
    y = min(max(y, 0.0), ny - 1.001)
    x = min(max(x, 0.0), nx - 1.001)
    a, b, c = int(z), int(y), int(x)
    u, v, w = z - a, y - b, x - c
    return (
        (g[a, b, c] * (1 - w) + g[a, b, c + 1] * w) * (1 - v) + (g[a, b + 1, c] * (1 - w) + g[a, b + 1, c + 1] * w) * v
    ) * (1 - u) + (
        (g[a + 1, b, c] * (1 - w) + g[a + 1, b, c + 1] * w) * (1 - v)
        + (g[a + 1, b + 1, c] * (1 - w) + g[a + 1, b + 1, c + 1] * w) * v
    ) * u


@nb.njit(parallel=True, fastmath=True, cache=True)
def _ridge(g, N, Q, thr, flag, off):
    nz, ny, nx = g.shape
    for z in nb.prange(nz):
        for y in range(ny):
            for x in range(nx):
                c = g[z, y, x]
                if c < thr:
                    continue
                Z, Y, X = z >> 1, y >> 1, x >> 1
                if Q[Z, Y, X] <= 0.05:
                    continue
                a, b, d = N[Z, Y, X, 0], N[Z, Y, X, 1], N[Z, Y, X, 2]
                p = _tri(g, z + a, y + b, x + d)
                m = _tri(g, z - a, y - b, x - d)
                if c < p or c <= m:
                    continue
                den = p + m - 2 * c
                t = 0.5 * (m - p) / den if den < -1e-9 else 0.0
                flag[z, y, x] = 1
                off[z, y, x] = min(0.75, max(-0.75, t))


@nb.njit(cache=True)
def _collect(flag, off, N, Q, n):
    P = np.empty((n, 3), np.float32)
    M = np.empty((n, 3), np.float32)
    V = np.empty((n, 3), np.int32)
    q = np.empty(n, np.float32)
    i = 0
    for z in range(flag.shape[0]):
        for y in range(flag.shape[1]):
            for x in range(flag.shape[2]):
                if flag[z, y, x]:
                    m = N[z >> 1, y >> 1, x >> 1]
                    t = off[z, y, x]
                    V[i, 0] = z
                    V[i, 1] = y
                    V[i, 2] = x
                    P[i, 0] = z + t * m[0]
                    P[i, 1] = y + t * m[1]
                    P[i, 2] = x + t * m[2]
                    M[i] = m
                    q[i] = Q[z >> 1, y >> 1, x >> 1]
                    i += 1
    return P, M, V, q


@nb.njit(parallel=True, cache=True)
def _thickness(mask, P, M, tmax):
    n = len(P)
    T = np.empty(n, np.float32)
    nz, ny, nx = mask.shape
    for i in nb.prange(n):
        s = 0.0
        for sg in (-1.0, 1.0):
            t = 0.5
            while t < tmax:
                z = int(round(P[i, 0] + sg * t * M[i, 0]))
                y = int(round(P[i, 1] + sg * t * M[i, 1]))
                x = int(round(P[i, 2] + sg * t * M[i, 2]))
                if z < 0 or y < 0 or x < 0 or z >= nz or y >= ny or x >= nx or not mask[z, y, x]:
                    break
                t += 0.5
            s += t
        T[i] = s
    return T


@nb.njit(cache=True)
def _find(p, i):
    while p[i] != i:
        p[i] = p[p[i]]
        i = p[i]
    return i


_HALF = np.array(
    [(a, b, c) for a in range(-1, 2) for b in range(-1, 2) for c in range(-1, 2) if (a, b, c) > (0, 0, 0)], np.int64
)


@nb.njit(cache=True)
def _patches(P, M, V, rid, cell, cos_min, off_max, half):
    """Ridge points that are lateral neighbours inside one cell form a patch. Returns point -> patch."""
    n = len(P)
    p = np.arange(n)
    nz, ny, nx = rid.shape
    for i in range(n):
        z, y, x = V[i]
        for k in range(len(half)):
            a, b, c = z + half[k, 0], y + half[k, 1], x + half[k, 2]
            if a < 0 or b < 0 or c < 0 or a >= nz or b >= ny or c >= nx:
                continue
            j = rid[a, b, c]
            if j < 0 or a // cell != z // cell or b // cell != y // cell or c // cell != x // cell:
                continue
            d = M[i, 0] * M[j, 0] + M[i, 1] * M[j, 1] + M[i, 2] * M[j, 2]
            if abs(d) < cos_min:
                continue
            h = abs((P[j, 0] - P[i, 0]) * M[i, 0] + (P[j, 1] - P[i, 1]) * M[i, 1] + (P[j, 2] - P[i, 2]) * M[i, 2])
            if h > off_max:
                continue
            ri, rj = _find(p, i), _find(p, j)
            if ri != rj:
                p[max(ri, rj)] = min(ri, rj)
    lab = np.empty(n, np.int32)
    m = 0
    for i in range(n):
        r = _find(p, i)
        if r == i:
            lab[i] = m
            m += 1
        else:
            lab[i] = lab[r]
    return lab, m


@nb.njit(cache=True)
def _patch_stats(P, M, T, lab, m):
    C = np.zeros((m, 3))
    N = np.zeros((m, 3))
    cnt = np.zeros(m, np.int64)
    Th = np.zeros(m)
    first = np.full(m, -1)
    for i in range(len(P)):
        k = lab[i]
        cnt[k] += 1
        Th[k] += T[i]
        if first[k] < 0:
            first[k] = i
        f = first[k]
        s = 1.0 if M[i, 0] * M[f, 0] + M[i, 1] * M[f, 1] + M[i, 2] * M[f, 2] >= 0 else -1.0
        for a in range(3):
            C[k, a] += P[i, a]
            N[k, a] += s * M[i, a]
    for k in range(m):
        s = math.sqrt(N[k, 0] ** 2 + N[k, 1] ** 2 + N[k, 2] ** 2) + 1e-12
        for a in range(3):
            C[k, a] /= cnt[k]
            N[k, a] /= s
        Th[k] /= cnt[k]
    return C, N, cnt, Th


class Surfels:
    """Ridge points (P, M normals, V voxel, T band thickness), patches (C, N, count, Th) and point -> patch."""


def foreground(pred):
    return pred > 0 if pred.dtype != np.float32 else pred > 0.5


def extract(pred, sigma=1.2, sigma_n=3.0, cell=8, thr=0.35, cos_min=0.8, off_max=0.9, tmax=16.0):
    """pred: binary/uint8/float surface prediction, (z, y, x)."""
    mask = foreground(pred)
    g = blur(mask.astype(np.float32), sigma)
    hs = tuple((s + 1) // 2 for s in g.shape)
    J = np.zeros((6,) + hs, np.float32)
    _tensor_half(g, J)
    for k in range(6):
        J[k] = blur(J[k], sigma_n / 2)
    N = np.zeros(hs + (3,), np.float32)
    Q = np.zeros(hs, np.float32)
    _normals_half(J, 1e-4, N, Q)
    del J
    flag = np.zeros(g.shape, np.uint8)
    off = np.zeros(g.shape, np.float32)
    _ridge(g, N, Q, thr, flag, off)
    s = Surfels()
    s.shape = g.shape
    s.P, s.M, s.V, s.Q = _collect(flag, off, N, Q, int(flag.sum()))
    del flag, off, g
    s.T = _thickness(mask, s.P, s.M, tmax)
    rid = np.full(s.shape, -1, np.int32)
    rid[tuple(s.V.T)] = np.arange(len(s.P), dtype=np.int32)
    s.rid = rid
    s.lab, s.m = _patches(s.P, s.M, s.V, rid, cell, cos_min, off_max, _HALF)
    s.C, s.N, s.cnt, s.Th = _patch_stats(s.P, s.M, s.T, s.lab, s.m)
    s.cell = cell
    return s
