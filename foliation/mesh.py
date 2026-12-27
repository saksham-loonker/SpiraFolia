"""Level sets -> supported, hole-closed, connected sheets with a low-distortion flattening."""

import numpy as np
import numba as nb
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import splu
from .field import _inside


@nb.njit(cache=True)
def _cells(P, dims, c):
    """Points sorted into cubic cells of c voxels (counting sort): start offsets and order."""
    n = len(P)
    key = np.empty(n, np.int64)
    start = np.zeros(dims[0] * dims[1] * dims[2] + 1, np.int64)
    for i in range(n):
        k = [min(max(int(P[i, a] / c), 0), dims[a] - 1) for a in range(3)]
        key[i] = (k[0] * dims[1] + k[1]) * dims[2] + k[2]
        start[key[i] + 1] += 1
    for k in range(len(start) - 1):
        start[k + 1] += start[k]
    pos = start[:-1].copy()
    order = np.empty(n, np.int64)
    for i in range(n):
        order[pos[key[i]]] = i
        pos[key[i]] += 1
    return start, order


@nb.njit(parallel=True, cache=True)
def _support(V, W, P, val, sheet, start, order, dims, c, r):
    """Sheet of the nearest ridge point of the same layer within r voxels, or -1. Same layer: windings within half a turn."""
    n = len(V)
    out = np.full(n, -1, np.int32)
    for i in nb.prange(n):
        bd = r * r
        z, y, x = V[i]
        for a in range(max(int((z - r) / c), 0), min(int((z + r) / c) + 1, dims[0])):
            for b in range(max(int((y - r) / c), 0), min(int((y + r) / c) + 1, dims[1])):
                for d in range(max(int((x - r) / c), 0), min(int((x + r) / c) + 1, dims[2])):
                    k = (a * dims[1] + b) * dims[2] + d
                    for e in range(start[k], start[k + 1]):
                        j = order[e]
                        if abs(val[j] - W[i]) > 0.45:
                            continue
                        q = (P[j, 0] - z) ** 2 + (P[j, 1] - y) ** 2 + (P[j, 2] - x) ** 2
                        if q < bd:
                            bd = q
                            out[i] = sheet[j]
    return out


@nb.njit(cache=True)
def _spread(lab, ptr, nbr):
    """Give every unlabelled vertex the sheet of the closest labelled one (breadth first along the mesh)."""
    n = len(lab)
    q = np.empty(n, np.int64)
    h = t = 0
    lab = lab.copy()
    for v in range(n):
        if lab[v] >= 0:
            q[t] = v
            t += 1
    while h < t:
        v = q[h]
        h += 1
        for e in range(ptr[v], ptr[v + 1]):
            u = nbr[e]
            if lab[u] < 0:
                lab[u] = lab[v]
                q[t] = u
                t += 1
    return lab


@nb.njit(cache=True)
def _adj(n, Q):
    ptr = np.zeros(n + 1, np.int64)
    for q in range(len(Q)):
        for a in range(4):
            ptr[Q[q, a] + 1] += 2
    for v in range(n):
        ptr[v + 1] += ptr[v]
    pos = ptr[:-1].copy()
    nbr = np.empty(ptr[-1], np.int32)
    for q in range(len(Q)):
        for a in range(4):
            v = Q[q, a]
            nbr[pos[v]] = Q[q, (a + 1) & 3]
            nbr[pos[v] + 1] = Q[q, (a + 3) & 3]
            pos[v] += 2
    return ptr, nbr


@nb.njit(cache=True)
def _geodesic(V, ptr, nbr, src, dmax):
    """Distance along the mesh from a vertex set (label-correcting sweep; exact enough for a radius test)."""
    n = len(V)
    d = np.full(n, np.float32(1e9))
    q = np.empty(n, np.int64)
    inq = np.zeros(n, np.bool_)
    h = t = c = 0
    for v in range(n):
        if src[v]:
            d[v] = 0
            q[t] = v
            t = (t + 1) % n
            c += 1
            inq[v] = True
    while c > 0:
        v = q[h]
        h = (h + 1) % n
        c -= 1
        inq[v] = False
        for e in range(ptr[v], ptr[v + 1]):
            u = nbr[e]
            w = d[v] + np.sqrt((V[u, 0] - V[v, 0]) ** 2 + (V[u, 1] - V[v, 1]) ** 2 + (V[u, 2] - V[v, 2]) ** 2)
            if w < d[u] - 1e-3 and w <= dmax:
                d[u] = w
                if not inq[u]:
                    q[t] = u
                    t = (t + 1) % n
                    c += 1
                    inq[u] = True
    return d


@nb.njit(parallel=True, cache=True)
def _smooth(V, ptr, nbr, lam):
    W = V.copy()
    for v in nb.prange(len(V)):
        n = ptr[v + 1] - ptr[v]
        if n < 8:
            continue  # boundary vertices stay
        for a in range(3):
            s = 0.0
            for e in range(ptr[v], ptr[v + 1]):
                s += V[nbr[e], a]
            W[v, a] += lam * (s / n - V[v, a])
    return W


@nb.njit(parallel=True, cache=True)
def _agree(lab, Q):
    """Quads whose four corners carry the same label."""
    out = np.empty(len(Q), np.bool_)
    for q in nb.prange(len(Q)):
        l = lab[Q[q, 0]]
        out[q] = lab[Q[q, 1]] == l and lab[Q[q, 2]] == l and lab[Q[q, 3]] == l
    return out


@nb.njit(parallel=True, cache=True)
def _areas(V, Q):
    out = np.empty(len(Q), np.float32)
    for q in nb.prange(len(Q)):
        a, b, c, d = Q[q]
        u0, u1, u2 = V[c, 0] - V[a, 0], V[c, 1] - V[a, 1], V[c, 2] - V[a, 2]
        v0, v1, v2 = V[d, 0] - V[b, 0], V[d, 1] - V[b, 1], V[d, 2] - V[b, 2]
        out[q] = 0.5 * np.sqrt((u1 * v2 - u2 * v1) ** 2 + (u2 * v0 - u0 * v2) ** 2 + (u0 * v1 - u1 * v0) ** 2)
    return out


@nb.njit(cache=True)
def _components(n, Q):
    """Connected components of the quads: for every vertex the smallest vertex index in its component."""
    p = np.arange(n).astype(np.int32)
    for q in range(len(Q)):
        a = Q[q, 0]
        while p[a] != a:
            p[a] = p[p[a]]
            a = p[a]
        for k in range(1, 4):
            b = Q[q, k]
            while p[b] != b:
                p[b] = p[p[b]]
                b = p[b]
            if a < b:
                p[b] = a
            elif b < a:
                p[a] = b
                a = b
    for v in range(n):
        p[v] = p[p[v]]  # parents have smaller indices, so one pass flattens
    return p


class Sheets:
    """V (zyx), L layer index, W winding (= L without an axis), Q quads, comp (per vertex; -1 unused), sup (supported by the prediction, else bridged)."""


def supporter(P, val, sheet, r=3.0):
    """visit() for field.level_sets: the sheet of the nearest ridge point of the same winding, or -1."""
    val = val.astype(np.float32)
    sheet = sheet.astype(np.int32)

    def visit(V, W, lo, hi):
        k = _inside(P, lo - 2.0 * r, hi + 2.0 * r)
        p = P[k] - (lo - 2 * r).astype(np.float32)
        dims = tuple(int(np.ceil(e / 4)) + 1 for e in hi - lo + 4 * r)
        start, order = _cells(p, dims, 4.0)
        return _support(V - (lo - 2 * r).astype(np.float32), W, p, val[k], sheet[k], start, order, dims, 4.0, r)

    return visit


def extract(V, L, W, Q, lab, fill=24.0, min_area=1500.0, smooth=4, join=False):
    """lab: per vertex the sheet the solver connected its ridge point to, -1 where the prediction does not support it.

    The mesh never joins two different ones, unless `join` says that equal winding is proof enough (large regions with an axis)."""
    n = len(V)
    sup = lab >= 0
    ptr, nbr = _adj(n, Q)
    if not join:
        Q = Q[_agree(_spread(lab, ptr, nbr), Q)]
        ptr, nbr = _adj(n, Q)
    far = _geodesic(V, ptr, nbr, sup, fill + 4.0) > fill  # morphological closing on the surface: dilate by `fill` ...
    keep = _geodesic(V, ptr, nbr, far, fill + 4.0) > fill  # ... erode by `fill`: holes close, outer edges do not grow
    keep |= sup
    del ptr, nbr, far
    Q = Q[_agree(np.where(keep, 0, np.arange(1, n + 1, dtype=np.int32)), Q)]
    comp = _components(n, Q)
    area = np.bincount(comp[Q[:, 0]], _areas(V, Q), n)
    Q = Q[area[comp[Q[:, 0]]] >= min_area]
    used = np.zeros(n, bool)
    used[Q.ravel()] = True
    m = (np.cumsum(used) - 1).astype(np.int32)
    root = (np.cumsum(used & (comp == np.arange(n, dtype=np.int32))) - 1).astype(np.int32)
    s = Sheets()
    s.V = V[used]
    s.L = L[used]
    s.W = W[used]
    s.Q = m[Q]
    s.sup = sup[used]
    s.comp = root[comp[used]]
    del m, root, comp, area, used, Q, keep
    s.area = np.bincount(s.comp[s.Q[:, 0]], _areas(s.V, s.Q)) if len(s.Q) else np.zeros(0)
    ptr, nbr = _adj(len(s.V), s.Q)
    for _ in range(smooth):
        s.V = _smooth(_smooth(s.V, ptr, nbr, 0.5), ptr, nbr, -0.53)  # Taubin: no shrinkage
    return s


def flatten(V, Q, iters=12):
    """As-rigid-as-possible flattening (free boundary), started from the z direction. Returns uv in voxels and per-triangle stretch."""
    T = Q if Q.shape[1] == 3 else np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    n = len(V)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    e1 = b - a
    l1 = np.linalg.norm(e1, axis=1) + 1e-9
    X = e1 / l1[:, None]
    N = np.cross(e1, c - a)
    A2 = np.linalg.norm(N, axis=1)
    ok = A2 > 1e-6
    T, a, b, c, l1, X, N, A2 = (v[ok] for v in (T, a, b, c, l1, X, N, A2))
    Y = np.cross(N / A2[:, None], X)
    P = np.stack(
        [
            np.zeros((len(T), 2)),
            np.stack([l1, 0 * l1], 1),
            np.stack([np.einsum('ij,ij->i', c - a, X), np.einsum('ij,ij->i', c - a, Y)], 1),
        ],
        1,
    )
    # gradient operator per triangle: J = [U^T G]
    G = (
        np.stack([P[:, 1] - P[:, 2], P[:, 2] - P[:, 0], P[:, 0] - P[:, 1]], 1)[:, :, ::-1]
        * np.array([1.0, -1.0])
        / A2[:, None, None]
    )
    m = len(T)
    W = A2 / 2
    r = np.repeat(np.arange(m), 3)
    col = T.ravel()
    Gx = coo_matrix((G[:, :, 0].ravel(), (r, col)), (m, n)).tocsr()
    Gy = coo_matrix((G[:, :, 1].ravel(), (r, col)), (m, n)).tocsr()
    D = diags(W)
    Lp = (Gx.T @ D @ Gx + Gy.T @ D @ Gy).tocsc()
    # start: every triangle turned so that the scroll's z direction points up, integrated in one linear solve. A long
    # strip then starts straight, which a conformal start does not give and few iterations could not repair.
    zl = np.stack([X[:, 0], Y[:, 0]], 1)
    zl /= np.linalg.norm(zl, axis=1, keepdims=True) + 1e-9
    R = np.stack([np.stack([zl[:, 1], -zl[:, 0]], 1), zl], 1)
    _, c = connected_components(Lp, directed=False)
    pin = np.zeros(n)
    pin[np.unique(c, return_index=True)[1]] = (
        1.0  # one fixed vertex per piece; anything softer would shorten long strips
    )
    lu = splu((Lp + diags(pin)).tocsc())
    for it in range(iters + 1):
        rhs = np.stack([Gx.T @ (W * R[:, k, 0]) + Gy.T @ (W * R[:, k, 1]) for k in range(2)], 1)
        U = lu.solve(rhs)
        J = np.stack([Gx @ U, Gy @ U], 2)  # (m, 2, 2): dU/dP
        S, sg, Vt = np.linalg.svd(J)
        d = np.sign(np.linalg.det(S @ Vt))
        S[:, :, 1] *= d[:, None]
        R = S @ Vt
    sg[:, 1] *= d
    return U, T, sg, W


@nb.njit(cache=True)
def _raster(U, T, V, sup, shape, out, conf):
    for t in range(len(T)):
        a, b, c = T[t]
        x0, y0, x1, y1, x2, y2 = U[a, 0], U[a, 1], U[b, 0], U[b, 1], U[c, 0], U[c, 1]
        det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(det) < 1e-12:
            continue
        for r in range(
            max(int(np.ceil(min(y0, y1, y2) - 1e-6)), 0), min(int(np.floor(max(y0, y1, y2) + 1e-6)) + 1, shape[0])
        ):
            for q in range(
                max(int(np.ceil(min(x0, x1, x2) - 1e-6)), 0), min(int(np.floor(max(x0, x1, x2) + 1e-6)) + 1, shape[1])
            ):
                l1 = ((q - x0) * (y2 - y0) - (x2 - x0) * (r - y0)) / det
                l2 = ((x1 - x0) * (r - y0) - (q - x0) * (y1 - y0)) / det
                l0 = 1 - l1 - l2
                if l0 < -1e-6 or l1 < -1e-6 or l2 < -1e-6:
                    continue
                for k in range(3):
                    out[r, q, k] = l0 * V[a, k] + l1 * V[b, k] + l2 * V[c, k]
                conf[r, q] = l0 * sup[a] + l1 * sup[b] + l2 * sup[c]


def to_grid(U, T, V, sup, step):
    """Flattened mesh -> regular grid of xyz... stored as (z, y, x); missing nodes are -1. Rows follow the scroll's z axis."""
    A = np.c_[U - U.mean(0)]
    g = np.linalg.lstsq(np.c_[A, np.ones(len(A))], V[:, 0], rcond=None)[0][:2]
    g /= np.linalg.norm(g) + 1e-12
    R = np.array([[g[1], -g[0]], [g[0], g[1]]])
    W = A @ R.T
    W = (W - W.min(0)) / step
    sh = (int(W[:, 1].max() + 1e-6) + 1, int(W[:, 0].max() + 1e-6) + 1)
    out = np.full(sh + (3,), -1.0, np.float32)
    conf = np.zeros(sh, np.float32)
    _raster(W, T.astype(np.int64), V.astype(np.float64), sup.astype(np.float64), sh, out, conf)
    out[(out < 0) & (out > -1e-3)] = 0  # rounding on the face of the volume; -1 means missing
    return out, conf


def distortion(sg, W):
    """Area share with both stretches within 10 % of isometric, flipped share, and the stretch that 95 % of the area stays below."""
    s1, s2 = sg[:, 0], sg[:, 1]
    w = W / W.sum()
    r = np.maximum(s1, 1 / np.maximum(s2, 1e-3))
    o = np.argsort(r)
    return dict(
        iso10=float(w[(s1 < 1.1) & (s2 > 1 / 1.1)].sum()),
        flipped=float(w[s2 <= 0].sum()),
        stretch95=float(r[o][min(np.searchsorted(np.cumsum(w[o]), 0.95), len(r) - 1)]),
    )


def triangles(Q):
    """Quads or triangles after vertices were merged: collapsed, repeated and folded ones are dropped."""
    T = Q if Q.shape[1] == 3 else np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])].astype(np.int64)
    if not len(T):
        return T
    r = np.argmin(T, 1)
    T = np.stack([T[np.arange(len(T)), (r + a) % 3] for a in range(3)], 1)
    n = int(T.max()) + 1  # smallest vertex first

    def runs(b, c):
        p = T[:, 0] * n + b
        o = np.lexsort((c, p))
        return o, (np.diff(p[o]) == 0) & (np.diff(c[o]) == 0)

    o, same = runs(T[:, 1], T[:, 2])
    T = T[o[np.r_[True, ~same]]]
    o, same = runs(T[:, 1:].min(1), T[:, 1:].max(1))
    k = np.ones(len(T), bool)
    k[o[1:][same]] = k[o[:-1][same]] = False
    return T[k]


def close(V, T, sup, fill, min_area):
    """Holes up to about twice `fill` across are closed, larger unsupported parts and small pieces are dropped. For triangle meshes.

    Returns vertices, triangles, support and the piece of every vertex, largest piece first."""
    n = len(V)
    i, j = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]).T
    A = coo_matrix((np.ones(2 * len(i), np.int8), (np.r_[i, j], np.r_[j, i])), (n, n)).tocsr()
    ptr, nbr = A.indptr.astype(np.int64), A.indices.astype(np.int32)
    V32 = V.astype(np.float32)
    far = _geodesic(V32, ptr, nbr, sup > 0.5, fill + 8.0) > fill
    keep = (_geodesic(V32, ptr, nbr, far, fill + 8.0) > fill) | (sup > 0.5)
    T = T[keep[T].all(1)]
    if not len(T):
        return V[:0], T, sup[:0], np.zeros(0, int)
    comp = connected_components(
        coo_matrix((np.ones(2 * len(T), np.int8), (T[:, :2].ravel(), T[:, 1:].ravel())), (n, n)), directed=False
    )[1]
    c = comp[T[:, 0]]
    area = np.bincount(
        c, 0.5 * np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1), comp.max() + 1
    )
    rank = np.empty(len(area), int)
    rank[np.argsort(-area, kind='stable')] = np.arange(len(area))
    T = T[area[c] >= min_area]
    u = np.unique(T)
    new = np.full(n, -1)
    new[u] = np.arange(len(u))
    return V[u], new[T], sup[u], rank[comp[u]]


def coarsen(V, W, Q, sup, size):
    """Vertex clustering inside one sheet (cells of `size` voxels). Returns V, T, sup.

    W: winding. Two wraps in one cell differ by one there, so a cell is split wherever its sorted windings jump."""
    k = np.floor(V / size).astype(np.int64)
    k -= k.min(0)
    d = k.max(0) + 1
    key = (k[:, 0] * d[1] + k[:, 1]) * d[2] + k[:, 2]
    o = np.lexsort((W, key))
    g = np.empty(len(V), np.int64)
    g[o] = np.cumsum(np.r_[False, (np.diff(key[o]) != 0) | (np.diff(W[o]) > 0.5)])
    c = np.bincount(g)
    W = np.stack([np.bincount(g, V[:, a]) / c for a in range(3)], 1)
    T = triangles(g[Q])
    n = len(W)
    _, comp = connected_components(
        coo_matrix((np.ones(2 * len(T), np.int8), (T[:, :2].ravel(), T[:, 1:].ravel())), (n, n)), directed=False
    )
    T = T[comp[T[:, 0]] == np.argmax(np.bincount(comp[T[:, 0]]))]
    u = np.unique(T)
    m = np.full(n, -1)
    m[u] = np.arange(len(u))
    return W[u], m[T], (np.bincount(g, sup.astype(float)) / c)[u]


def surface(s, k, step=10.0, size=6.0):
    """Sheet k as a regular (rows, cols, zyx) grid with `step` voxels between nodes, a support map and distortion figures."""
    v = np.nonzero(s.comp == k)[0]
    new = np.full(len(s.V), -1)
    new[v] = np.arange(len(v))
    V, T, sup = coarsen(s.V[v].astype(np.float64), s.W[v], new[s.Q[s.comp[s.Q[:, 0]] == k]], s.sup[v], size)
    U, T, sg, W = flatten(V, T)
    g, conf = to_grid(U, T, V, sup, step)
    return g, conf, distortion(sg, W)
