"""Prediction (any size) -> sheets. Tiles are only a way to compute: the relation graph equals that of one big window."""

import time
import numpy as np
from . import surfels, graph, solve, field, mesh

CELL, HALO = 8, 48  # halo covers every filter and the stacking probes' useful range


class Patches:
    """Merged patches of all tiles: C, N, cnt, Th and the ridge points (P, lab)."""


ALONE = 8  # a second prediction counts only where the first has nothing within this many voxels


class Region:
    """Picklable reader of a box of a volume: read(lo, hi) in box coordinates, zero outside the box.

    With `second`, another prediction as a Region of the same box, the result is 1 where the first prediction has a surface and 2
    where only the second one has, more than ALONE voxels from anything in the first. A wrap that the first one misses is a
    whole pitch away from its neighbours; what the second one adds closer to them is an edge or a detached layer."""

    def __init__(self, path, origin, shape, level='0', second=None):
        self.path, self.origin, self.shape, self.level = path, np.asarray(origin, int), tuple(shape), level
        self.second = second

    def __call__(self, lo, hi):
        if self.second is None:
            return self.read(lo, hi)
        from scipy.ndimage import uniform_filter

        lo, hi, g = np.asarray(lo, int), np.asarray(hi, int), ALONE + 1
        a, b = (surfels.foreground(r(lo - g, hi + g)) for r in (self.read, self.second))
        b &= uniform_filter(a.astype(np.float32), 2 * ALONE + 1) < 1e-6
        return (a + 2 * b.astype(np.uint8))[g:-g, g:-g, g:-g]

    def read(self, lo, hi):
        from .io import Volume

        if not hasattr(self, 'v'):
            self.v = Volume(self.path, self.level)
        lo, hi = np.asarray(lo, int), np.asarray(hi, int)
        a, b = np.clip(lo, 0, self.shape), np.clip(hi, 0, self.shape)
        out = np.zeros(hi - lo, self.v.a.dtype)
        if (b > a).all():
            out[tuple(slice(p, q) for p, q in zip(a - lo, b - lo))] = self.v.read(self.origin + a, self.origin + b)
        return out


def _job(args):
    import numba

    numba.set_num_threads(1)
    return _tile(*args)


def _tile(read, lo, hi, shape, probes, tmax):
    """Surfels and relations of one tile. Only what its core owns is returned, keyed by global voxel index."""
    a = np.asarray(lo) - HALO
    b = np.asarray(hi) + HALO
    V = read(a, b)
    s = surfels.extract(V, cell=CELL)
    own = ((s.V >= HALO) & (s.V < np.asarray(hi) - np.asarray(lo) + HALO)).all(1)
    glob = s.V.astype(np.int64) + a + HALO  # shifted by HALO so that it is never negative
    big = np.asarray(shape, np.int64) + 2 * HALO + 1
    lin = (glob[:, 0] * big[1] + glob[:, 1]) * big[2] + glob[:, 2]
    key = np.full(s.m, np.iinfo(np.int64).max)
    np.minimum.at(key, s.lab, lin)
    core = np.zeros(s.m, bool)
    core[s.lab[own]] = True  # a patch lives in one cell, and cells never straddle a core
    ci, cj, cn, hi_, hj_, hs, hn, hd = graph.relations(s, core, probes=probes, tmax=tmax)
    c = np.nonzero(core)[0]
    new = np.full(s.m, -1)
    new[c] = np.arange(len(c))
    pts = own
    P = s.P[pts] + a.astype(np.float32)
    other = {}
    if getattr(read, 'second', None) is not None:  # patches that only the second prediction has
        other['other'] = (np.bincount(s.lab, V[tuple(s.V.T)] == 2, s.m) > 0.5 * s.cnt)[c]
    return dict(
        **other,
        key=key[c],
        C=s.C[c] + a,
        N=s.N[c],
        cnt=s.cnt[c],
        Th=s.Th[c],
        P=P,
        lab=new[s.lab[pts]].astype(np.int32),
        cont=(key[ci], key[cj], cn),
        hits=(key[hi_], key[hj_], hs, hn, hd),
    )


def sheets(
    read,
    shape,
    tile=512,
    a=1.0,
    b=None,
    probes=6,
    tmax=40.0,
    axis=None,
    join=False,
    workers=1,
    min_points=150,
    h=2.0,
    fill=24.0,
    min_area=1500.0,
    log=print,
):
    """read(lo, hi) -> uint8 prediction for that box (zeros outside the volume). Returns mesh.Sheets in ROI coordinates."""
    if b is None:
        b = 0.001 if axis is None else 0.05  # around an axis a skipped winding is wrong for a whole turn
    t0 = time.time()
    say = lambda m: log(f'[{time.time() - t0:7.1f}s] {m}') if log else None
    jobs = [
        ((z, y, x), tuple(min(l + tile, n) for l, n in zip((z, y, x), shape)))
        for z in range(0, shape[0], tile)
        for y in range(0, shape[1], tile)
        for x in range(0, shape[2], tile)
    ]
    parts = []
    if workers > 1 and len(jobs) > 1:  # read must be picklable (see Region)
        from multiprocessing import get_context

        pool = get_context('spawn').Pool(min(workers, len(jobs)), maxtasksperchild=8)
        it = pool.imap(_job, [(read, lo, hi, shape, probes, tmax) for lo, hi in jobs])
    else:
        pool = None
        it = (_tile(read, lo, hi, shape, probes, tmax) for lo, hi in jobs)
    for r in it:
        parts.append(r)
        say(f'tile {len(parts)}/{len(jobs)}: {len(r["key"])} patches')
    if pool:
        pool.close()
        pool.join()
    off = np.r_[0, np.cumsum([len(p['key']) for p in parts])]
    key = np.concatenate([p['key'] for p in parts])
    od = np.argsort(key)
    ks = key[od]
    cat = lambda k: np.concatenate([p[k] for p in parts])

    def find(k):
        i = np.minimum(np.searchsorted(ks, k), len(ks) - 1)
        return np.where(ks[i] == k, od[i], -1)

    s = Patches()
    s.m = len(key)
    s.C, s.N, s.cnt, s.Th, s.P = cat('C'), cat('N'), cat('cnt'), cat('Th'), cat('P')
    s.cell = CELL
    s.lab = np.concatenate([p['lab'] + o for p, o in zip(parts, off)]).astype(np.int32)
    ci, cj, cn = (np.concatenate([p['cont'][k] for p in parts]) for k in range(3))
    ci, cj = find(ci), find(cj)
    k = (ci >= 0) & (cj >= 0)
    hs = [np.concatenate([p['hits'][q] for p in parts]) for q in range(5)]
    del parts
    hi_, hj_ = find(hs[0]), find(hs[1])
    q = (hi_ >= 0) & (hj_ >= 0)
    cont, hits = (ci[k], cj[k], cn[k]), (hi_[q], hj_[q], hs[2][q], hs[3][q], hs[4][q])
    del hs, hi_, hj_, ci, cj, cn, k, q, r
    g, p, x, q, good = solve.layers(
        s, lambda axis: graph.assemble(s, cont, hits, probes=probes, axis=axis), a, b, axis, log=say
    )
    del cont, hits
    optimal = p.optimal
    say(
        f'graph: {g.m} patches, {len(g.ci)} continuity ({int(g.bridge.sum())} across gaps), {len(g.si)} stacking relations'
    )
    say(f'solved: energy {p.energy(x)}, certified optimal {optimal}, layer indices {x.min()}..{x.max()}')
    ok = (good & (np.bincount(q, s.cnt)[q] >= min_points))[s.lab]
    val = field.winding(s, g, x, ok)
    G, gv = field.ghosts(s, g, x, ok, val)
    P = s.P[ok]
    sheet = q[s.lab[ok]].astype(np.int32)
    del s, g, p, ok  # large regions: keep only what the mesh needs
    f = field.layer_field(np.r_[P, G], np.r_[val, gv], shape, h=h, tile=tile)
    del G, gv
    visit = mesh.supporter(P, val, sheet)
    del P, val, sheet
    V, L, W, Q, lab = field.level_sets(f, h, axis, tile=tile, visit=visit)
    say(f'field {f.shape}, {len(Q)} level-set quads')
    del f, visit
    m = mesh.extract(V, L, W, Q, lab, fill=fill, min_area=min_area, join=join)
    m.optimal = optimal
    say(f'{len(m.area)} sheets, {m.area.sum():.0f} vox^2, {100 * (1 - m.sup.mean()):.1f}% bridged')
    return m
