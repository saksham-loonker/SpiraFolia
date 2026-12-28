"""How firmly is each written piece, and each part of it, held at its wrap number? Exact slip margins of the solve (margin.py).

    foliation-confidence WORK SURFACES --umbilicus AXIS [--umbilicus-scale F] [--workers 3]

WORK is the work directory of foliation-scroll that wrote SURFACES. The joint problem is built and solved again; the labels
must equal those in layersNNN.npz (checked; it stops otherwise), so no wrap number changes. Then, by one minimum cut each in
the residual graph of the optimum (exact: margin.py proves and tests it):

  piece margin   for every written piece: the least extra energy, in units of the weight of one firm contact, if the piece
                 moved by one wrap (up or down, the cheaper) while every other written piece keeps its number;
  part margin    for every part of a piece that lies on one sheet (patches joined by satisfied contacts) and has at least
                 150 ridge points: the same with the part in place of the piece, so that a part can be weaker than its piece.

The published confidence is the margin per ridge point of the set that would move (the density): margins grow with the size
of a piece, and on the hand-made segments of Scroll 1 the raw margin did not tell right points from wrong ones (area under
the curve 0.46 to 0.49), while the density did (0.67 to 0.73 at z 8320 and 9984; a test written down before it was run at
z 8320; dev/protocol_log.md).

Written into SURFACES: confidence.tif in every piece (float32, per vertex: the density of the part of the patch nearest to
the vertex on the same turn, or of the piece where that part is smaller; -1 where the grid has no vertex), part.tif (int32,
the part of each vertex, -1 for none), confidence_parts.npz (every margin and size), and, in turns.json, per piece
`confidence` (its density) and `margin` (its raw margin). A margin of 0 means another labelling is exactly as good: that
piece or part could as well sit one wrap off. foliation-pcl copies the values into relative_windings.json."""

import argparse
import glob
import json
import os
import time
import numpy as np
from scipy.spatial import cKDTree
from . import io, margin
from .scroll import Joint, Scroll

NEAR = 6.0  # a patch belongs to a piece if its centre lies this close to one of the piece's vertices (voxels)
SMALL = 150  # ridge points: smaller parts get the margin of their piece (the solve's own min_points)


def _job(a):
    M, up, hold = _STATE[0], _STATE[1][a[0]], _STATE[2]
    hold = hold[~np.isin(hold, up, assume_unique=False)]
    t = time.time()
    v = min(M.cut(up, hold)[0], M.cut(hold, up)[0]) / margin.SCALE if len(hold) else np.inf
    return a, v, time.time() - t


def _cuts(M, sets, hold, workers):
    """Margin of every node set in `sets` against `hold` (minus the set itself)."""
    global _STATE
    from multiprocessing import get_all_start_methods, get_context

    _STATE = M, sets, hold
    out = np.full(len(sets), np.nan)
    if 'fork' not in get_all_start_methods():
        for i in range(len(sets)):
            _, out[i], _ = _job((i,))
        return out
    with get_context('fork').Pool(workers) as pool:
        for (i,), v, _ in pool.imap_unordered(_job, [(i,) for i in range(len(sets))], chunksize=1):
            out[i] = v
    return out


def pieces(folder, origin):
    """Every written piece: name, turn, grid (rows, cols, zyx) in voxels of the region, valid mask."""
    out = []
    for d in sorted(glob.glob(os.path.join(folder, 'w*_*'))):
        if not os.path.exists(os.path.join(d, 'x.tif')):
            continue
        g, meta = io.read_tifxyz(d)
        ok = (g > 0).all(-1)
        out.append((os.path.basename(d), int(meta['foliation']['turn']), g.astype(np.float64) - origin, ok, d))
    return out


def run(work, folder, centre, workers=3, log=print, margins=True):
    t0 = time.time()
    say = lambda m: log(f'[{time.time() - t0:7.1f}s] {m}')
    me = json.load(open(os.path.join(work, 'region.json')))
    s = Scroll(
        me['path'],
        me['origin'],
        me['shape'],
        centre,
        work,
        me['level'],
        hand=me.get('hand'),
        second=me.get('second'),
        slab=me.get('slab', 256),
        log=None,
    )
    s.relations()
    fib = os.path.exists(s.file('fibres000.npz'))
    J = Joint(
        range(s.n),
        lambda k: s.load('relations', k),
        lambda k: s.load('patches', k),
        threads=fib and (lambda k: s.load('fibres', k)),
    )
    say(f'{s.n} slabs, {J.n} nodes')
    x, ok = J.solve()
    if not ok:
        raise ValueError('the solve is not certified optimal')
    shift = set()
    for k in range(s.n):
        L = s.load('layers', k)['x'].astype(np.int64)
        shift |= set(np.unique(x[J.at[k] + J.group[k]] - L).tolist())
    if len(shift) != 1:
        raise ValueError(f'the labels differ from layersNNN.npz: offsets {sorted(shift)[:5]}')
    x = x - shift.pop()
    say('labels identical to the written ones')
    M = margin.Margins(J.final, x)
    say('residual graph ready')

    # patches: centre, node, turn
    C, node = [], []
    for k in range(s.n):
        p = s.load('patches', k)
        C.append(p['C'].astype(np.float32))
        node.append(J.at[k] + J.group[k])
    C, node = np.concatenate(C), np.concatenate(node)
    turn = x[node]
    P = pieces(folder, s.origin)
    piece_of = np.full(J.n, -1)  # node -> piece (most of its patches)
    vert_node = []
    order = np.argsort(turn, kind='stable')
    bounds = np.searchsorted(turn[order], np.arange(turn.min(), turn.max() + 2))
    for n in sorted({t for _, t, *_ in P}):
        if not turn.min() <= n <= turn.max():
            [vert_node.append(None) for _, t, *_ in P if t == n]
            continue
        here = order[bounds[n - turn.min()] : bounds[n - turn.min() + 1]]
        tree = cKDTree(C[here])
        V, owner = [], []
        for idx, (_, t, g, okg, _) in enumerate(P):
            if t != n:
                continue
            V.append(g[okg])
            owner.append(np.full(okg.sum(), idx))
            d, j = tree.query(g[okg], workers=workers)
            vert_node.append((idx, node[here[j]]))
        V, owner = np.concatenate(V), np.concatenate(owner)
        d, j = cKDTree(V).query(C[here], distance_upper_bound=NEAR, workers=workers)
        hit = np.isfinite(d)
        key = node[here[hit]].astype(np.int64) * (len(P) + 1) + owner[j[hit]]
        u, c = np.unique(key, return_counts=True)
        nd, pc = u // (len(P) + 1), u % (len(P) + 1)
        best = np.lexsort((-c, nd))
        first = np.r_[True, nd[best][1:] != nd[best][:-1]]
        piece_of[nd[best][first]] = pc[best][first]
    vert_node = {v[0]: v[1] for v in vert_node if v is not None}
    written = np.nonzero(piece_of >= 0)[0]
    sets = [np.nonzero(piece_of == i)[0] for i in range(len(P))]
    say(f'{len(P)} pieces hold {len(written)} of {J.n} nodes')
    pp = np.array([J.cnt[v].sum() for v in sets])  # ridge points of every piece
    pm = _cuts(M, sets, written, workers) if margins else np.full(len(P), np.nan)
    say(f'piece margins done: median {np.nanmedian(pm):.2f}, zero for {int((pm == 0).sum())} pieces')

    q = J.sheets(x)
    has = piece_of >= 0  # parts: the nodes of one piece that lie on one sheet
    key = piece_of[has].astype(np.int64) * (int(q.max()) + 1) + q[has]
    parts, inv = np.unique(key, return_inverse=True)
    pts = np.bincount(inv, J.cnt[has], len(parts))
    big = np.nonzero(pts >= SMALL)[0]
    nodes = np.nonzero(has)[0]
    o = np.argsort(inv, kind='stable')
    b = np.searchsorted(inv[o], np.arange(len(parts) + 1))
    say(f'{len(big)} parts of pieces (one sheet each, at least {SMALL} ridge points) of {len(parts)}')
    sm = np.full(len(parts), np.nan)
    if margins:
        sm[big] = _cuts(M, [nodes[o[b[i] : b[i + 1]]] for i in big], written, workers)
    say(f'part margins done: median {np.nanmedian(sm) if len(big) else float("nan"):.2f}')

    rows = json.load(open(os.path.join(folder, 'turns.json')))
    by = {r['name']: r for r in rows['pieces']}
    import tifffile

    np.savez(
        os.path.join(folder, 'confidence_parts.npz'),
        names=np.array([p[0] for p in P]),
        piece_margin=pm,
        piece_points=pp,
        part_key=parts,
        part_points=pts,
        part_margin=sm,
        sheets=int(q.max()) + 1,
    )
    for idx, (name, _, g, okg, d) in enumerate(P):
        c = np.full(okg.shape, -1.0, np.float32)
        part = np.full(okg.shape, -1, np.int32)
        if idx in vert_node:
            k = np.searchsorted(parts, idx * (int(q.max()) + 1) + q[vert_node[idx]])
            k = np.minimum(k, len(parts) - 1)
            hit = (parts[k] == idx * (int(q.max()) + 1) + q[vert_node[idx]]) & (pts[k] >= SMALL)
            part[okg] = np.where(hit, k, -1)
            v = np.where(hit, sm[k] / np.maximum(pts[k], 1), np.nan)
            c[okg] = np.where(np.isfinite(v), v, pm[idx] / max(pp[idx], 1))
        tifffile.imwrite(os.path.join(d, 'part.tif'), part, compression='zlib')
        if not margins:
            continue
        tifffile.imwrite(os.path.join(d, 'confidence.tif'), c, compression='zlib')
        if name in by:
            ok = np.isfinite(pm[idx])
            by[name]['confidence'] = float(pm[idx] / max(pp[idx], 1)) if ok else None
            by[name]['margin'] = float(pm[idx]) if ok else None
            by[name].setdefault('unverified', not name.endswith('_0'))  # pieces after the largest of their turn
    rows['confidence'] = dict(
        unit='weight of one firm contact per ridge point',
        piece='least extra energy if the piece moved by one wrap against all other written pieces (margin, exact), divided by its ridge points',
        vertex='confidence.tif: the same for the part of the piece on the sheet under the vertex, or the whole piece where that part is small',
        tested='higher confidence, more points right on the hand-made segments of Scroll 1: area under the curve 0.73 / 0.67 per vertex at z 8320 / 9984',
        unverified='not the largest piece of its turn; on the hand-made segments of Scroll 1 at z 8320 and 9984 such pieces were right '
        'at 92.5% and 68.1% of their points, the largest pieces at 97.4% and 90.5%',
    )
    if margins:
        json.dump(rows, open(os.path.join(folder, 'turns.json'), 'w'), indent=1)
    say('written')
    return pm, sm


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('work')
    p.add_argument('surfaces')
    p.add_argument('--umbilicus', required=True, help='the axis used for the solve (as foliation-scroll)')
    p.add_argument('--umbilicus-scale', type=float, default=1.0)
    p.add_argument('--workers', type=int, default=3)
    p.add_argument('--sizes-only', action='store_true', help='no cuts: write part.tif and confidence_parts.npz only')
    a = p.parse_args(argv)
    run(
        a.work,
        a.surfaces,
        io.load_umbilicus(a.umbilicus, a.umbilicus_scale),
        a.workers,
        log=lambda m: print(m, flush=True),
        margins=not a.sizes_only,
    )


if __name__ == '__main__':
    main()
