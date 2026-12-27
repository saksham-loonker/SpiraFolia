"""The winding density as a second opinion on every gap between two patches that face each other.

The Vesuvius Challenge publishes, for every scan, how many wraps are crossed per voxel along the sheet normal (`grad_mag`, with
the normal in `nx`, `ny`). Summed along the way between two stacked patches this says how many wraps apart they should be: about 1
for neighbours, 2 where the surface prediction missed one, little for two layers of one split sheet. turncount and sheetwalk weigh
their gaps by the same volume; here it changes the price of a relation and adds none, so the solve stays as large as it was."""

import json
import os
import numpy as np
from . import io


class Density:
    """`path` is the published *.lasagna.json. `to` as in fibres.Fibres: from its voxels to those of the surface prediction."""

    def __init__(s, path, to=4.0):
        s.path = path
        s.to = np.c_[np.eye(3) * to, np.zeros(3)] if np.ndim(to) == 0 else np.asarray(to, float)
        if path.startswith('http'):
            import requests

            r = requests.get(path, timeout=60)
            r.raise_for_status()
            g = r.json()['groups']
        else:
            with open(path) as f:
                g = json.load(f)['groups']
        at = os.path.dirname(path)
        s.at = [f'{at}/{g[c]["zarr"]}'.rsplit('/', 1) for c in ('grad_mag', 'nx', 'ny')]

    def read(s, lo, hi):
        c = np.stack(np.meshgrid(*zip(lo, hi), indexing='ij'), -1).reshape(-1, 3)
        q = np.linalg.solve(s.to[:, :3], (c - s.to[:, 3]).T).T
        a, b = np.maximum(np.floor(q.min(0)).astype(int) - 1, 0), np.ceil(q.max(0)).astype(int) + 1
        return [io.Volume(*v).read(a, b) for v in s.at], a

    def crossed(s, box, P, E, n=9, block=1 << 20):
        """Wraps between P and E (up to one common factor), -1 where there is no density on most of the way."""
        (G, X, Y), a = box
        inv = np.linalg.inv(s.to[:, :3])
        size = np.array(G.shape) - 1
        out = np.zeros(len(P), np.float32)
        for k in range(0, len(P), block):
            p, u = P[k : k + block], E[k : k + block] - P[k : k + block]
            v = u @ inv.T  # the same way in density voxels, z y x
            scale = np.linalg.norm(s.to[:, 0])
            T, none = np.zeros(len(p), np.float32), np.zeros(len(p), np.int8)
            for t in (np.arange(n) + 0.5) / n:
                q = (p + u * t - s.to[:, 3]) @ inv.T - 0.5 - a
                q = tuple(np.clip(np.rint(q), 0, size).astype(np.int32).T)
                g, x, y = (
                    G[q].astype(np.float32),
                    X[q] / np.float32(127.5) - 1,
                    Y[q] / np.float32(127.5) - 1,
                )
                z = np.sqrt(np.maximum(0, 1 - x * x - y * y))
                T += g * np.abs(z * v[:, 0] + y * v[:, 1] + x * v[:, 2]).astype(np.float32) * np.float32(scale)
                none += g == 0
            out[k : k + block] = np.where(none > n // 2, -1, T / n)
        return out


def prices(n, mode):
    """Kink further out by, weight below the kink, weight above it (in place of b) for pairs that are n wraps apart by density."""
    known = n >= 0
    one = known * np.exp(-0.5 * ((n - 1) / 0.25) ** 2)
    far = np.zeros(len(n), np.int64)
    lo, hi = np.ones(len(n)), np.full(len(n), 0.05)
    if 'e' in mode:  # an empty number between direct neighbours costs more
        hi = 0.05 + one * float(os.environ.get('H_E', 0.3))
    if 's' in mode:  # two layers of one sheet need not be a wrap apart
        lo = np.where(known, np.clip((n - 0.2) / 0.4, 0.1, 1), 1.0)
    if 'm' in mode:  # a wrap is missing in between
        m = known & (n > 1.6) & (n < 2.5)
        far[m], lo[m], hi[m] = 1, 0.5, 0.1
    return far, lo, hi
