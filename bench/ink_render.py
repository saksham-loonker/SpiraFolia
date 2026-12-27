"""Flattened pictures of the team's published 3D ink prediction of Scroll 1 on surfaces written by foliation-scroll.

    python bench/ink_render.py OUT DEST w094_0 w136_0 ...     OUT is the --out of foliation-scroll

One pixel is one voxel of 9.6 um (level 2 of the 2.4 um prediction ink3d-20260428123845-v3-78k-fullsup): the strongest value
within +-8 voxels of the surface along its normal, dark = ink. Black: no surface. Nothing is chosen or tuned from these
pictures; no detector is run here."""

import os
import sys
from collections import OrderedDict
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from foliation import io  # noqa: E402
from foliation.render import render  # noqa: E402

INK = ('https://vesuvius-challenge-open-data.s3.amazonaws.com/PHercParis4/representations/predictions/ink-3d/'
       '20260411134726-ink3d-20260428123845-v3-78k-fullsup.zarr')


class Cached:
    """Box reads from a chunked volume, each chunk fetched once while it stays among the last `keep`."""

    def __init__(s, path, level, keep=16):
        s.v, s.keep, s.cache, s.fetched = io.Volume(path, level), keep, OrderedDict(), 0
        s.c = np.array(s.v.a.chunks)

    def chunk(s, i):
        if i not in s.cache:
            lo = np.array(i) * s.c
            s.cache[i] = s.v.read(lo, lo + s.c)
            s.fetched += 1
            while len(s.cache) > s.keep:
                s.cache.popitem(last=False)
        s.cache.move_to_end(i)
        return s.cache[i]

    def read(s, lo, hi):
        out = np.zeros(hi - lo, np.uint8)
        for i in np.ndindex(*((hi - 1) // s.c - lo // s.c + 1)):
            i = tuple(int(x) for x in lo // s.c + i)
            o = np.array(i) * s.c
            a, b = np.maximum(lo, o), np.minimum(hi, o + s.c)
            out[tuple(slice(*p) for p in zip(a - lo, b - lo))] = s.chunk(i)[tuple(slice(*p) for p in zip(a - o, b - o))]
        return out


def main(out, dest, *names):
    os.makedirs(dest, exist_ok=True)
    v = Cached(INK, '2')
    for n in names:
        g, meta = io.read_tifxyz(os.path.join(out, n))
        img, ok = render(g, 1 / meta['scale'][0], v.read, range(-8, 9), 'max', columns=16)
        pic = np.where(ok, 255 - np.clip(img, 0, 255), 0).astype(np.uint8)
        f = os.path.join(dest, f'{n}.jpg')
        Image.fromarray(pic).save(f, quality=85)
        x = img[ok]
        print(f, pic.shape, f'pixels {ok.sum()} mean {x.mean():.1f} share>=128 {(x >= 128).mean():.4f} chunks so far {v.fetched}', flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:])
