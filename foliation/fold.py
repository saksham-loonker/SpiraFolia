"""Which way is out where the axis cannot say: the lasagna normals, given one sign.

The normals of the lasagna volumes form a dense smooth field, but the sign of each vector is arbitrary. Where the field is clearly
radial the axis fixes it; from those cells it spreads over the field itself, the most similar neighbour first (windvote does the
same for its own field). Cells without data and cells near the axis take no part."""

import numba as nb
import numpy as np
from . import io
from .surfels import _top_eig

LASAGNA = (
    'https://vesuvius-challenge-open-data.s3.amazonaws.com/PHercParis4/representations/predictions/lasagna/'
    '20260411134726-lasagna-20260419180421-L2/PHercParis4-20260411134726-las-sd2-5b17ff6c_{}.ome.zarr'
)
VOXEL = 4  # our voxels per voxel of level 4
OPTIONS = dict(
    cell=4,  # voxels of level 4 per side of a cell of the field
    seed=0.5,  # |cosine to the outward direction| beyond which the axis fixes the sign of a cell
    core=64.0,  # voxels around the axis left out
    match=0.7,  # |cosine| between a patch and the field below which the field says nothing about it
)


def options(text):
    """'1' or 'cell=1,seed=0.8' -> OPTIONS with these changes."""
    o = dict(OPTIONS)
    for q in text.split(','):
        if '=' in q:
            k, v = q.split('=')
            o[k] = type(OPTIONS[k])(v)
    return o


@nb.njit(parallel=True, cache=True)
def _cells(X, Y, D, c):
    """Principal direction of the normals (z, y, x) in every cube of c voxels that has data."""
    nz, ny, nx = X.shape[0] // c, X.shape[1] // c, X.shape[2] // c
    N = np.zeros((nz, ny, nx, 3), np.float32)
    for z in nb.prange(nz):
        for y in range(ny):
            for x in range(nx):
                zz = yy = xx = zy = zx = yx = 0.0
                m = 0
                for u in range(z * c, (z + 1) * c):
                    for v in range(y * c, (y + 1) * c):
                        for w in range(x * c, (x + 1) * c):
                            if D[u, v, w] == 0:
                                continue
                            a = X[u, v, w] / 127.5 - 1.0
                            b = Y[u, v, w] / 127.5 - 1.0
                            g = np.sqrt(max(0.0, 1.0 - a * a - b * b))
                            zz += g * g
                            yy += b * b
                            xx += a * a
                            zy += g * b
                            zx += g * a
                            yx += b * a
                            m += 1
                if 2 * m >= c * c * c:
                    p, q, r, _ = _top_eig(zz, yy, xx, zy, zx, yx)
                    N[z, y, x, 0], N[z, y, x, 1], N[z, y, x, 2] = p, q, r
    return N


@nb.njit(cache=True)
def _spread(N, seed, shape, buckets=1024):
    """Signs (+1 out, -1 in, 0 not reached). N: flat (n, 3); seed: the sign where the axis decides, else 0.

    A maximum spanning forest rooted in the seeds, over 6 neighbours, edge weight |cosine|: every cell waits in the bucket of
    its most similar signed neighbour."""
    nz, ny, nx = shape
    n = nz * ny * nx
    sign = seed.copy()
    done = np.zeros(n, np.bool_)
    key = np.full(n, -1, np.int32)
    nxt = np.full(n, -1, np.int64)
    prv = np.full(n, -1, np.int64)
    head = np.full(buckets, -1, np.int64)
    step = np.array([ny * nx, -ny * nx, nx, -nx, 1, -1])
    top = -1

    def neighbours(i):
        z, y, x = i // (ny * nx), (i // nx) % ny, i % nx
        return (z < nz - 1, z > 0, y < ny - 1, y > 0, x < nx - 1, x > 0)

    order = np.nonzero(seed)[0]
    for i in order:
        done[i] = True
    k = 0
    while True:
        if k < len(order):
            i = order[k]
            k += 1
        else:
            while top >= 0 and head[top] < 0:
                top -= 1
            if top < 0:
                break
            i = head[top]
            head[top] = nxt[i]
            if nxt[i] >= 0:
                prv[nxt[i]] = -1
            done[i] = True
        has = neighbours(i)
        for e in range(6):
            if not has[e]:
                continue
            j = i + step[e]
            if done[j] or (N[j, 0] == 0 and N[j, 1] == 0 and N[j, 2] == 0):
                continue
            d = N[i, 0] * N[j, 0] + N[i, 1] * N[j, 1] + N[i, 2] * N[j, 2]
            b = min(int(abs(d) * buckets), buckets - 1)
            if b <= key[j]:
                continue
            if key[j] >= 0:  # out of its old bucket
                if prv[j] >= 0:
                    nxt[prv[j]] = nxt[j]
                else:
                    head[key[j]] = nxt[j]
                if nxt[j] >= 0:
                    prv[nxt[j]] = prv[j]
            key[j] = b
            prv[j] = -1
            nxt[j] = head[b]
            if head[b] >= 0:
                prv[head[b]] = j
            head[b] = j
            sign[j] = sign[i] if d >= 0 else -sign[i]
            top = max(top, b)
    for i in range(n):
        if not done[i]:
            sign[i] = 0
    return sign


class Field:
    """Outward normals on a grid over a region. `origin`, `shape`: the region in voxels of the surface prediction; nothing
    outside it is read. `centre(z)`: the axis in coordinates of the region."""

    def __init__(s, origin, shape, centre, o, volumes=LASAGNA, log=None):
        s.o = o
        origin, shape = np.asarray(origin), np.asarray(shape)
        lo, hi = -(-origin // VOXEL), (origin + shape) // VOXEL
        s.shift = lo * VOXEL - origin
        X, Y, D = (io.Volume(volumes.format(n), '4').read(lo, hi) for n in ('nx', 'ny', 'grad_mag'))
        N = _cells(X, Y, D, o['cell'])
        del X, Y, D
        s.size = o['cell'] * VOXEL
        grid = N.shape[:3]
        seed = np.zeros(grid, np.int8)
        yy, xx = ((np.arange(grid[a]) + 0.5) * s.size - 0.5 + s.shift[a] for a in (1, 2))
        for z in range(grid[0]):
            c = centre(np.array([(z + 0.5) * s.size - 0.5 + s.shift[0]]))[0]
            dy, dx = (yy - c[1])[:, None], (xx - c[2])[None, :]
            r = np.hypot(dy, dx)
            N[z][r < o['core']] = 0
            cos = (N[z, ..., 1] * dy + N[z, ..., 2] * dx) / np.maximum(r, 1e-6)
            seed[z] = np.where(np.abs(cos) > o['seed'], np.sign(cos), 0)
        data = (N != 0).any(-1)
        sign = _spread(N.reshape(-1, 3), seed.ravel(), grid).reshape(grid)
        s.N = N * sign[..., None]
        if log:
            log(
                f'sign field {grid}: {data.sum()} cells with data, {(seed != 0).sum()} fixed by the axis, '
                f'{(data & (sign == 0)).sum()} not reached'
            )

    def faces(s, C, N):
        """+1 if the patch's normal points out, -1 if in, 0 if the field cannot say. C, N in coordinates of the region."""
        i = np.floor((C - s.shift + 0.5) / s.size).astype(int)
        i = np.clip(i, 0, np.array(s.N.shape[:3]) - 1)
        d = np.einsum('ij,ij->i', s.N[tuple(i.T)].astype(np.float64), N)
        d /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)
        return np.where(np.abs(d) > s.o['match'], np.sign(d), 0).astype(np.int8)
