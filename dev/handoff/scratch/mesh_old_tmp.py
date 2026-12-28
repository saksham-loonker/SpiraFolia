"""Level sets -> supported, hole-closed, connected sheets with a low-distortion flattening."""
import numpy as np
import numba as nb
from scipy.sparse import coo_matrix, csc_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import splu
from foliation.field import _inside


@nb.njit(cache=True)
def _cells(P, dims, c):
    """Points sorted into cubic cells of c voxels (counting sort): start offsets and order."""
    n = len(P); key = np.empty(n, np.int64); start = np.zeros(dims[0] * dims[1] * dims[2] + 1, np.int64)
    for i in range(n):
        k = [min(max(int(P[i, a] / c), 0), dims[a] - 1) for a in range(3)]
        key[i] = (k[0] * dims[1] + k[1]) * dims[2] + k[2]; start[key[i] + 1] += 1
    for k in range(len(start) - 1): start[k + 1] += start[k]
    pos = start[:-1].copy(); order = np.empty(n, np.int64)
    for i in range(n): order[pos[key[i]]] = i; pos[key[i]] += 1
    return start, order


@nb.njit(parallel=True, cache=True)
def _support(V, W, P, val, sheet, start, order, dims, c, r):
    """Sheet of the nearest ridge point of the same layer within r voxels, or -1. Same layer: windings within half a turn."""
    n = len(V); out = np.full(n, -1, np.int32)
    for i in nb.prange(n):
        bd = r * r; z, y, x = V[i]
        for a in range(max(int((z - r) / c), 0), min(int((z + r) / c) + 1, dims[0])):
            for b in range(max(int((y - r) / c), 0), min(int((y + r) / c) + 1, dims[1])):
                for d in range(max(int((x - r) / c), 0), min(int((x + r) / c) + 1, dims[2])):
                    k = (a * dims[1] + b) * dims[2] + d
                    for e in range(start[k], start[k + 1]):
                        j = order[e]
                        if abs(val[j] - W[i]) > 0.45: continue
                        q = (P[j, 0] - z) ** 2 + (P[j, 1] - y) ** 2 + (P[j, 2] - x) ** 2
                        if q < bd: bd = q; out[i] = sheet[j]
    return out


@nb.njit(cache=True)
def _spread(lab, ptr, nbr):
    """Give every unlabelled vertex the sheet of the closest labelled one (breadth first along the mesh)."""
    n = len(lab); q = np.empty(n, np.int64); h = t = 0; lab = lab.copy()
    for v in range(n):
        if lab[v] >= 0: q[t] = v; t += 1
    while h < t:
        v = q[h]; h += 1
        for e in range(ptr[v], ptr[v + 1]):
            u = nbr[e]
            if lab[u] < 0: lab[u] = lab[v]; q[t] = u; t += 1
    return lab


@nb.njit(cache=True)
def _adj(n, Q):
    ptr = np.zeros(n + 1, np.int64)
    for q in range(len(Q)):
        for a in range(4): ptr[Q[q, a] + 1] += 2
    for v in range(n): ptr[v + 1] += ptr[v]
    pos = ptr[:-1].copy(); nbr = np.empty(ptr[-1], np.int32)
    for q in range(len(Q)):
        for a in range(4):
            v = Q[q, a]
            nbr[pos[v]] = Q[q, (a + 1) & 3]; nbr[pos[v] + 1] = Q[q, (a + 3) & 3]; pos[v] += 2
    return ptr, nbr


@nb.njit(cache=True)
def _geodesic(V, ptr, nbr, src, dmax):
    """Distance along the mesh from a vertex set (label-correcting sweep; exact enough for a radius test)."""
    n = len(V); d = np.full(n, np.float32(1e9)); q = np.empty(n, np.int64); inq = np.zeros(n, np.bool_); h = t = c = 0
    for v in range(n):
        if src[v]: d[v] = 0; q[t] = v; t = (t + 1) % n; c += 1; inq[v] = True
    while c > 0:
        v = q[h]; h = (h + 1) % n; c -= 1; inq[v] = False
        for e in range(ptr[v], ptr[v + 1]):
            u = nbr[e]; w = d[v] + np.sqrt((V[u, 0] - V[v, 0]) ** 2 + (V[u, 1] - V[v, 1]) ** 2 + (V[u, 2] - V[v, 2]) ** 2)
            if w < d[u] - 1e-3 and w <= dmax:
                d[u] = w
                if not inq[u]: q[t] = u; t = (t + 1) % n; c += 1; inq[u] = True
    return d


@nb.njit(parallel=True, cache=True)
def _smooth(V, ptr, nbr, lam):
    W = V.copy()
    for v in nb.prange(len(V)):
        n = ptr[v + 1] - ptr[v]
        if n < 8: continue                                    # boundary vertices stay
        for a in range(3):
            s = 0.0
            for e in range(ptr[v], ptr[v + 1]): s += V[nbr[e], a]
            W[v, a] += lam * (s / n - V[v, a])
    return W


class Sheets:
    """V (zyx), L layer index, W winding (= L without an axis), Q quads, comp (per vertex; -1 unused), sup (supported by the prediction, else bridged)."""


def supporter(P, val, sheet, r=3.0):
    """visit() for field.level_sets: the sheet of the nearest ridge point of the same winding, or -1."""
    val = val.astype(np.float32); sheet = sheet.astype(np.int32)

    def visit(V, W, lo, hi):
        k = _inside(P, lo - 2.0 * r, hi + 2.0 * r); p = P[k] - (lo - 2 * r).astype(np.float32); dims = tuple(int(np.ceil(e / 4)) + 1 for e in hi - lo + 4 * r); start, order = _cells(p, dims, 4.0)
        return _support(V - (lo - 2 * r).astype(np.float32), W, p, val[k], sheet[k], start, order, dims, 4.0, r)
    return visit


def extract(V, L, W, Q, lab, fill=24.0, min_area=1500.0, smooth=4, join=False):
    """lab: per vertex the sheet the solver connected its ridge point to, -1 where the prediction does not support it.

    The mesh never joins two different ones, unless `join` says that equal winding is proof enough (large regions with an axis)."""
    n = len(V); sup = lab >= 0; ptr, nbr = _adj(n, Q); lab = np.where(sup, 0, -1).astype(np.int32) if join else lab; lab = _spread(lab, ptr, nbr)
    Q = Q[(lab[Q] == lab[Q[:, :1]]).all(1)]; ptr, nbr = _adj(n, Q)
    d1 = _geodesic(V, ptr, nbr, sup, fill + 4.0)              # morphological closing on the surface: dilate by `fill` ...
    d2 = _geodesic(V, ptr, nbr, d1 > fill, fill + 4.0)        # ... erode by `fill`: holes close, outer edges do not grow
    keep = sup | (d2 > fill)
    q = Q[keep[Q].all(1)]
    _, comp = connected_components(coo_matrix((np.ones(3 * len(q), np.int8), (q[:, [0, 1, 2]].ravel(), q[:, [1, 2, 3]].ravel())), (n, n)), directed=False)
    A = np.linalg.norm(np.cross(V[q[:, 2]] - V[q[:, 0]], V[q[:, 3]] - V[q[:, 1]]), axis=1) / 2
    area = np.bincount(comp[q[:, 0]], A, comp.max() + 1); ok = area >= min_area; q = q[ok[comp[q[:, 0]]]]
    used = np.zeros(n, bool); used[q.ravel()] = True; m = np.cumsum(used) - 1
    s = Sheets(); s.V = V[used]; s.L = L[used]; s.W = W[used]; s.Q = m[q].astype(np.int32); s.sup = sup[used]
    s.comp = np.unique(comp[used], return_inverse=True)[1]; s.area = np.bincount(s.comp[s.Q[:, 0]], np.linalg.norm(np.cross(s.V[s.Q[:, 2]] - s.V[s.Q[:, 0]], s.V[s.Q[:, 3]] - s.V[s.Q[:, 1]]), axis=1) / 2)
    ptr, nbr = _adj(len(s.V), s.Q)
    for _ in range(smooth): s.V = _smooth(_smooth(s.V, ptr, nbr, 0.5), ptr, nbr, -0.53)   # Taubin: no shrinkage
    return s


def flatten(V, Q, iters=12):
    """As-rigid-as-possible flattening (free boundary), started from the z direction. Returns uv in voxels and per-triangle stretch."""
    T = Q if Q.shape[1] == 3 else np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); n = len(V)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    e1 = b - a; l1 = np.linalg.norm(e1, axis=1) + 1e-9; X = e1 / l1[:, None]; N = np.cross(e1, c - a); A2 = np.linalg.norm(N, axis=1)
    ok = A2 > 1e-6; T, a, b, c, l1, X, N, A2 = (v[ok] for v in (T, a, b, c, l1, X, N, A2))
    Y = np.cross(N / A2[:, None], X); P = np.stack([np.zeros((len(T), 2)), np.stack([l1, 0 * l1], 1), np.stack([np.einsum('ij,ij->i', c - a, X), np.einsum('ij,ij->i', c - a, Y)], 1)], 1)
    # gradient operator per triangle: J = [U^T G]
    G = np.stack([P[:, 1] - P[:, 2], P[:, 2] - P[:, 0], P[:, 0] - P[:, 1]], 1)[:, :, ::-1] * np.array([1.0, -1.0]) / A2[:, None, None]
    m = len(T); W = A2 / 2; r = np.repeat(np.arange(m), 3); col = T.ravel()
    Gx = coo_matrix((G[:, :, 0].ravel(), (r, col)), (m, n)).tocsr(); Gy = coo_matrix((G[:, :, 1].ravel(), (r, col)), (m, n)).tocsr(); D = diags(W)
    Lp = (Gx.T @ D @ Gx + Gy.T @ D @ Gy).tocsc()
    # start: every triangle turned so that the scroll's z direction points up, integrated in one linear solve. A long
    # strip then starts straight, which a conformal start does not give and few iterations could not repair.
    zl = np.stack([X[:, 0], Y[:, 0]], 1); zl /= np.linalg.norm(zl, axis=1, keepdims=True) + 1e-9
    R = np.stack([np.stack([zl[:, 1], -zl[:, 0]], 1), zl], 1)
    lu = splu((Lp + 1e-8 * diags(np.ones(n))).tocsc())
    for it in range(iters + 1):
        rhs = np.stack([Gx.T @ (W * R[:, k, 0]) + Gy.T @ (W * R[:, k, 1]) for k in range(2)], 1); U = lu.solve(rhs)
        J = np.stack([Gx @ U, Gy @ U], 2)                    # (m, 2, 2): dU/dP
        S, sg, Vt = np.linalg.svd(J); d = np.sign(np.linalg.det(S @ Vt)); S[:, :, 1] *= d[:, None]; R = S @ Vt
    sg[:, 1] *= d
    return U, T, sg, W


@nb.njit(cache=True)
def _raster(U, T, V, sup, shape, out, conf):
    for t in range(len(T)):
        a, b, c = T[t]; x0, y0, x1, y1, x2, y2 = U[a, 0], U[a, 1], U[b, 0], U[b, 1], U[c, 0], U[c, 1]
        det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(det) < 1e-12: continue
        for r in range(max(int(np.ceil(min(y0, y1, y2))), 0), min(int(np.floor(max(y0, y1, y2))) + 1, shape[0])):
            for q in range(max(int(np.ceil(min(x0, x1, x2))), 0), min(int(np.floor(max(x0, x1, x2))) + 1, shape[1])):
                l1 = ((q - x0) * (y2 - y0) - (x2 - x0) * (r - y0)) / det; l2 = ((x1 - x0) * (r - y0) - (q - x0) * (y1 - y0)) / det; l0 = 1 - l1 - l2
                if l0 < -1e-6 or l1 < -1e-6 or l2 < -1e-6: continue
                for k in range(3): out[r, q, k] = l0 * V[a, k] + l1 * V[b, k] + l2 * V[c, k]
                conf[r, q] = l0 * sup[a] + l1 * sup[b] + l2 * sup[c]


def to_grid(U, T, V, sup, step):
    """Flattened mesh -> regular grid of xyz... stored as (z, y, x); missing nodes are -1. Rows follow the scroll's z axis."""
    A = np.c_[U - U.mean(0)]; g = np.linalg.lstsq(np.c_[A, np.ones(len(A))], V[:, 0], rcond=None)[0][:2]; g /= np.linalg.norm(g) + 1e-12
    R = np.array([[g[1], -g[0]], [g[0], g[1]]]); W = A @ R.T; W = (W - W.min(0)) / step
    sh = (int(W[:, 1].max()) + 1, int(W[:, 0].max()) + 1); out = np.full(sh + (3,), -1.0, np.float32); conf = np.zeros(sh, np.float32)
    _raster(W, T.astype(np.int64), V.astype(np.float64), sup.astype(np.float64), sh, out, conf)
    return out, conf


def distortion(sg, W):
    """Area share with both stretches within 10 % of isometric, flipped share, and the stretch that 95 % of the area stays below."""
    s1, s2 = sg[:, 0], sg[:, 1]; w = W / W.sum(); r = np.maximum(s1, 1 / np.maximum(s2, 1e-3)); o = np.argsort(r)
    return dict(iso10=float(w[(s1 < 1.1) & (s2 > 1 / 1.1)].sum()), flipped=float(w[s2 <= 0].sum()), stretch95=float(r[o][min(np.searchsorted(np.cumsum(w[o]), 0.95), len(r) - 1)]))


def coarsen(V, L, Q, sup, size):
    """Vertex clustering inside one sheet (cells of `size` voxels, never across layers). Returns V, T, sup."""
    k = np.floor(V / size).astype(np.int64); k -= k.min(0); d = k.max(0) + 1; l = L.astype(np.int64) - L.min()
    key = ((l * d[0] + k[:, 0]) * d[1] + k[:, 1]) * d[2] + k[:, 2]
    _, g, c = np.unique(key, return_inverse=True, return_counts=True); W = np.stack([np.bincount(g, V[:, a]) / c for a in range(3)], 1)
    T = g[np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])]
    r = np.argmin(T, 1); T = np.stack([T[np.arange(len(T)), (r + a) % 3] for a in range(3)], 1); T = np.unique(T, axis=0)
    _, h = np.unique(np.sort(T, 1), axis=0, return_inverse=True); T = T[np.bincount(h)[h] == 1]     # drop pairs folded onto each other
    n = len(W); _, comp = connected_components(coo_matrix((np.ones(2 * len(T), np.int8), (T[:, :2].ravel(), T[:, 1:].ravel())), (n, n)), directed=False)
    T = T[comp[T[:, 0]] == np.argmax(np.bincount(comp[T[:, 0]]))]; u = np.unique(T); m = np.full(n, -1); m[u] = np.arange(len(u))
    return W[u], m[T], (np.bincount(g, sup.astype(float)) / c)[u]


def surface(s, k, step=10.0, size=6.0):
    """Sheet k as a regular (rows, cols, zyx) grid with `step` voxels between nodes, a support map and distortion figures."""
    v = np.nonzero(s.comp == k)[0]; new = np.full(len(s.V), -1); new[v] = np.arange(len(v))
    V, T, sup = coarsen(s.V[v].astype(np.float64), s.L[v], new[s.Q[s.comp[s.Q[:, 0]] == k]], s.sup[v], size)
    U, T, sg, W = flatten(V, T); g, conf = to_grid(U, T, V, sup, step)
    return g, conf, distortion(sg, W)
