"""foliation PREDICTION --origin Z Y X --size Z Y X --out DIR"""

import argparse
import json
import os
import time
import numpy as np
from . import graph, io, mesh, pipeline


def main(argv=None):
    p = argparse.ArgumentParser(
        prog='foliation', description='Turn a surface prediction into separate, connected, flattened sheets.'
    )
    p.add_argument('prediction', help='zarr / OME-Zarr (local path, https:// or s3://), .npy or .tif; foreground > 0')
    p.add_argument('--origin', type=int, nargs=3, default=(0, 0, 0), metavar=('Z', 'Y', 'X'))
    p.add_argument(
        '--size', type=int, nargs=3, default=None, metavar=('Z', 'Y', 'X'), help='default: to the end of the volume'
    )
    p.add_argument('--out', required=True)
    p.add_argument('--tile', type=int, default=512, help='multiple of 8; only affects memory')
    p.add_argument(
        '--umbilicus',
        help='JSON with the scroll axis; needed when the region contains it, and turns layer numbers into winding numbers',
    )
    p.add_argument(
        '--umbilicus-scale', type=float, default=1.0, help='multiply axis coordinates by this to get prediction voxels'
    )
    p.add_argument(
        '--fill',
        type=float,
        default=None,
        help='close holes up to about twice this radius, in voxels (default 24, with --strip 100)',
    )
    p.add_argument(
        '--strip',
        action='store_true',
        help='with --umbilicus: pieces with matching winding numbers form one surface, so a scroll unrolls into one strip',
    )
    p.add_argument('--workers', type=int, default=1, help='processes for reading and patch extraction, about 2 GB each')
    p.add_argument('--min-area', type=float, default=5000.0, help='drop sheets smaller than this, in square voxels')
    p.add_argument('--step', type=float, default=10.0, help='voxels between tifxyz nodes')
    p.add_argument('--obj', action='store_true', help='also write each sheet as an OBJ quad mesh')
    p.add_argument('--level', default='0', help='OME-Zarr level')
    a = p.parse_args(argv)
    if a.tile % pipeline.CELL:
        p.error(f'--tile must be a multiple of {pipeline.CELL}')
    if a.strip and not a.umbilicus:
        p.error('--strip needs --umbilicus')
    fill = a.fill if a.fill is not None else (100.0 if a.strip else 24.0)
    v = io.Volume(a.prediction, a.level)
    o = np.array(a.origin)
    size = tuple(int(k) for k in (a.size if a.size else np.array(v.shape) - o))
    ax = None
    if a.umbilicus:
        f = io.load_umbilicus(a.umbilicus, a.umbilicus_scale)
        ax = graph.Axis(lambda z: f(np.asarray(z) + o[0]) - o, None)
    t = time.time()
    m = pipeline.sheets(
        pipeline.Region(a.prediction, o, size, a.level),
        size,
        tile=a.tile,
        axis=ax,
        join=a.strip,
        workers=a.workers,
        fill=fill,
        min_area=a.min_area,
    )
    os.makedirs(a.out, exist_ok=True)
    rows = []
    name = 'z%05d_y%05d_x%05d' % tuple(o)
    for r, k in enumerate(np.argsort(-m.area)):
        g, conf, d = mesh.surface(m, k, a.step)
        s = m.comp == k
        if min(g.shape[:2]) < 2:
            continue
        n = f'{name}_{r:04d}'
        ok = g[..., 0] >= 0
        g[ok] += o
        info = dict(
            winding=[float(m.W[s].min()), float(m.W[s].max())],
            area_vox2=float(m.area[k]),
            bridged=float(1 - m.sup[s].mean()),
            **d,
        )
        io.write_tifxyz(os.path.join(a.out, n), g, a.step, n, dict(foliation=info))
        rows.append(dict(name=n, **info))
        import tifffile

        tifffile.imwrite(os.path.join(a.out, n, 'support.tif'), (255 * conf).astype(np.uint8), compression='zlib')
        if a.obj:
            v0 = np.cumsum(s) - 1
            io.write_obj(os.path.join(a.out, n + '.obj'), m.V[s] + o, v0[m.Q[s[m.Q[:, 0]]]])
    with open(os.path.join(a.out, 'sheets.json'), 'w') as f:
        json.dump(
            dict(
                prediction=a.prediction,
                origin=[int(k) for k in o],
                size=size,
                optimal=bool(m.optimal),
                seconds=round(time.time() - t, 1),
                sheets=rows,
            ),
            f,
            indent=1,
        )
    print(f'{len(rows)} sheets written to {a.out} in {time.time() - t:.0f} s')


if __name__ == '__main__':
    main()
