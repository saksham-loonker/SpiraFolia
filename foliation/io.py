"""Reading surface predictions (OME-Zarr, zarr, npy, tif; local or http/s3) and writing tifxyz / OBJ / PLY-free meshes."""

import json
from functools import partial
import os
import numpy as np


class Volume:
    """Random box access to a (z, y, x) array; reads outside the volume return zeros."""

    def __init__(self, path, level='0'):
        self.path = path
        if path.startswith('s3://'):
            b, _, k = path[5:].partition('/')
            path = f'https://{b}.s3.amazonaws.com/{k}'
        if path.endswith('.npy'):
            self.a = np.load(path, mmap_mode='r')
        elif path.endswith(('.tif', '.tiff')):
            import tifffile

            self.a = tifffile.imread(path)
        else:
            import zarr

            store = (
                path
                if not path.startswith('http')
                else zarr.storage.FSStore(path, mode='r', exceptions=(KeyError, FileNotFoundError, PermissionError))
            )
            try:
                self.a = zarr.open_array(store, mode='r')
            except Exception:
                self.a = zarr.open_array(store, mode='r', path=level)
        if self.a.ndim != 3:
            raise ValueError(f'expected a 3-D volume, got shape {self.a.shape}')
        self.shape = tuple(self.a.shape)
        self.remote = path.startswith('http')

    def read(self, lo, hi):
        lo, hi = np.asarray(lo, int), np.asarray(hi, int)
        out = np.zeros(hi - lo, self.a.dtype)
        a, b = np.clip(lo, 0, self.shape), np.clip(hi, 0, self.shape)
        if (b <= a).any():
            return out
        ch = getattr(self.a, 'chunks', None)
        if ch is None:
            out[tuple(slice(p - l, q - l) for p, q, l in zip(a, b, lo))] = self.a[
                tuple(slice(p, q) for p, q in zip(a, b))
            ]
            return out
        from concurrent.futures import ThreadPoolExecutor  # one task per chunk: remote reads are latency bound

        jobs = [
            (z, y, x)
            for z in range(a[0] // ch[0], (b[0] - 1) // ch[0] + 1)
            for y in range(a[1] // ch[1], (b[1] - 1) // ch[1] + 1)
            for x in range(a[2] // ch[2], (b[2] - 1) // ch[2] + 1)
        ]

        def one(k):
            p = np.maximum(np.array(k) * ch, a)
            q = np.minimum((np.array(k) + 1) * ch, b)
            out[tuple(slice(s, e) for s, e in zip(p - lo, q - lo))] = self.a[tuple(slice(s, e) for s, e in zip(p, q))]

        with ThreadPoolExecutor(16 if self.remote else 4) as ex:
            list(ex.map(one, jobs))
        return out


def _axis_at(A, z):
    return np.stack([np.asarray(z, float), np.interp(z, A[:, 0], A[:, 1]), np.interp(z, A[:, 0], A[:, 2])], -1)


def load_umbilicus(path, scale=1.0):
    """Axis of the scroll as a function z -> (z, y, x). JSON with a list of points (dicts with x, y, z or [z, y, x] rows)."""
    d = json.load(open(path))
    pts = next((d[k] for k in ('control_points', 'points', 'umbilicus') if k in d), None) if isinstance(d, dict) else d
    if pts is None:
        raise ValueError(f'{path}: no list of points found')
    A = np.array([[p['z'], p['y'], p['x']] if isinstance(p, dict) else p[:3] for p in pts], float) * scale
    A = A[np.argsort(A[:, 0])]
    return partial(_axis_at, A)


def write_tifxyz(folder, grid, step, name, extra=None):
    """grid: (rows, cols, zyx), -1 where missing. Written in the layout VC3D and the Vesuvius tools read."""
    import tifffile

    os.makedirs(folder, exist_ok=True)
    ok = grid[..., 0] >= 0
    p = grid[ok]
    for k, c in enumerate('zyx'):
        tifffile.imwrite(
            os.path.join(folder, c + '.tif'), np.where(ok, grid[..., k], -1).astype(np.float32), compression='zlib'
        )
    meta = dict(
        type='seg',
        format='tifxyz',
        uuid=name,
        scale=[1.0 / step, 1.0 / step],
        bbox=[p.min(0)[::-1].tolist(), p.max(0)[::-1].tolist()],
    )
    meta.update(extra or {})
    with open(os.path.join(folder, 'meta.json'), 'w') as f:
        json.dump(meta, f, indent=1)


def read_channel(path):
    import tifffile

    return tifffile.imread(path)


def read_tifxyz(folder):
    import tifffile

    return np.stack([tifffile.imread(os.path.join(folder, c + '.tif')) for c in 'zyx'], -1), json.load(
        open(os.path.join(folder, 'meta.json'))
    )


def write_obj(path, V, Q, uv=None):
    """Quad mesh, vertices as x y z."""
    with open(path, 'w') as f:
        np.savetxt(f, V[:, ::-1], 'v %.3f %.3f %.3f')
        if uv is None:
            np.savetxt(f, Q + 1, 'f %d %d %d %d')
        else:
            np.savetxt(f, uv, 'vt %.4f %.4f')
            q = np.repeat(Q + 1, 2, 1)
            np.savetxt(f, q, 'f %d/%d %d/%d %d/%d %d/%d')
