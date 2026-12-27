"""Solved windings as point collections for a spiral fit.

    foliation-pcl SURFACES OUT --umbilicus AXIS.json --hand 1|-1 [--dz 64] [--rays 32] [--max-step 1]

SURFACES is a folder of surfaces written by foliation-scroll (wNNN_R tifxyz folders, turn in meta.json). OUT gets a
document in the vc_pointcollections JSON format (version 1) that Volume Cartographer writes and that vc_object_ingest
reads as a point-collection role:

  relative_windings.json  one collection per ray from the axis (every DZ voxels of height, RAYS directions per turn),
                          one point where each surface crosses it, wind_a = the winding of that surface along the ray.
                          A ray is cut where its winding steps the wrong way from the axis outward, or by more than
                          MAX_STEP (a sheet missing between two surfaces, or a numbering error between them: on the
                          hand-made segments of Scroll 1 such steps were right about 60% of the time, steps of one
                          93 to 99%); pieces of one point are left out. If foliation-confidence has run on SURFACES,
                          every point carries `confidence` (the slip margin at that vertex per ridge point of the
                          set it moves, foliation-confidence) and every collection `metadata.confidence`, the smallest of its points: a
                          weight for whoever uses the collections. The published spiral fit weighs point collections
                          per sampling group, not per point, so it does not read these by itself.

There is no same_windings.json: the pieces of one turn are not reliably one wrap. Of the 8 turns of PHerc0139 test 1 where
a point of more than one piece lies on the team's traces, 5 have pieces on different traced wraps.

Points are x y z in voxels of the surface prediction, as in the tifxyz files. The windings are relative
(winding_is_absolute false): the solve fixes them up to one number for the whole region."""

import argparse
import glob
import json
import os
import numpy as np
from . import io


def _turn(P, centre, hand):
    d = P[:, 1:] - centre(P[:, 0])[:, 1:]
    return hand * np.arctan2(d[:, 0], d[:, 1]) / (2 * np.pi), np.hypot(d[:, 0], d[:, 1])


def crossings(folder, centre, hand, dz=64.0, rays=32, near=10.0):
    """Rows (z index, ray, turn, piece, radius, wind_a, x, y, z, confidence): the vertex of each piece nearest each ray,
    within `near`; confidence from the piece's confidence.tif (foliation-confidence), nan without one."""
    rows = []
    for d in sorted({os.path.dirname(f) for f in glob.glob(os.path.join(folder, 'w*_*', 'x.tif'))}):
        g, meta = io.read_tifxyz(d)
        ok = (g > 0).all(-1)
        P = g[ok].astype(np.float64)
        f = os.path.join(d, 'confidence.tif')
        cf = io.read_channel(f)[ok].astype(np.float64) if os.path.exists(f) else np.full(len(P), np.nan)
        if not len(P):
            continue
        n = int(meta['foliation']['turn'])
        i = len(rows)
        t, r = _turn(P, centre, hand)
        zi, a = np.rint(P[:, 0] / dz), np.rint(t * rays)
        off = np.hypot(P[:, 0] - zi * dz, 2 * np.pi * r * (t - a / rays))
        k = (np.abs(P[:, 0] - zi * dz) <= near) & (2 * np.pi * r * np.abs(t - a / rays) <= near) & (r > 0)
        if not k.any():
            continue
        zi, a, t, r, off, P, cf = zi[k], a[k], t[k], r[k], off[k], P[k], cf[k]
        a = a % rays
        w = np.rint(n + t - ((a / rays + 0.5) % 1 - 0.5))  # winding along the ray, its angle taken in [-1/2, 1/2)
        o = np.lexsort((off, a, zi))
        first = np.r_[True, (np.diff(zi[o]) != 0) | (np.diff(a[o]) != 0)]
        o = o[first]
        rows.append(np.c_[zi[o], a[o], t[o], np.full(len(o), i), r[o], w[o], P[o][:, ::-1], cf[o]])
    return np.concatenate(rows) if rows else np.zeros((0, 10))


def collections(rows, dz=64.0, rays=32, max_step=1, near=10.0):
    """The document, and counts."""
    o = np.lexsort((rows[:, 4], rows[:, 1], rows[:, 0]))
    rows = rows[o]
    # the same sheet met twice on one ray (the end of one piece and the start of the next, as on the cut): keep one
    twice = np.r_[False, (np.diff(rows[:, 0]) == 0) & (np.diff(rows[:, 1]) == 0) & (np.diff(rows[:, 5]) == 0)]
    twice[1:] &= np.diff(rows[:, 4]) < near
    rows = rows[~twice]
    cut = np.nonzero(np.r_[True, (np.diff(rows[:, 0]) != 0) | (np.diff(rows[:, 1]) != 0), True])[0]
    steps = [np.diff(rows[a:b, 5]) for a, b in zip(cut[:-1], cut[1:])]
    way = np.sign(np.sum([np.sign(s).sum() for s in steps if len(s)]) or 1)
    rel, pid, splits, gaps = {}, 0, 0, 0
    for (a, b), s in zip(zip(cut[:-1], cut[1:]), steps):
        z, ray = int(rows[a, 0] * dz), int(rows[a, 1])
        bad = np.nonzero((np.sign(s) != way) | (np.abs(s) > max_step))[0] + 1  # nor a contradiction, nor a gap
        splits += int((np.sign(s) != way).sum())
        gaps += int(((np.sign(s) == way) & (np.abs(s) > max_step)).sum())
        for part in np.split(rows[a:b], bad):
            if len(part) < 2:
                continue
            pts = {}
            for q in part:
                pts[str(pid)] = dict(p=[round(float(v), 3) for v in q[6:9]], wind_a=float(q[5]))
                if len(q) > 9 and np.isfinite(q[9]):
                    pts[str(pid)]['confidence'] = float(f'{q[9]:.4g}')
                pid += 1
            meta = dict(winding_is_absolute=False)
            if len(part[0]) > 9 and np.isfinite(part[:, 9]).all():  # the weakest point: how sure the whole ray is
                meta['confidence'] = float(f'{part[:, 9].min():.4g}')
            rel[str(len(rel) + 1)] = dict(name=f'foliation z{z} ray{ray}of{rays}', metadata=meta, points=pts)
    doc = lambda c: dict(vc_pointcollections_json_version='1', collections=c)  # noqa: E731
    return (
        doc(rel),
        dict(
            collections=len(rel),
            met_twice=int(twice.sum()),
            split_at_wrong_steps=splits,
            split_at_gaps=gaps,
            ray_points=sum(len(c['points']) for c in rel.values()),
            outward=int(way),
        ),
    )


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('surfaces')
    p.add_argument('out')
    p.add_argument('--umbilicus', required=True, help='axis of the scroll, as for foliation-scroll')
    p.add_argument(
        '--hand', type=int, choices=(1, -1), required=True, help='direction of winding, as for foliation-scroll'
    )
    p.add_argument('--dz', type=float, default=64.0, help='voxels of height between rays')
    p.add_argument('--rays', type=int, default=32, help='rays per turn')
    p.add_argument('--max-step', type=int, default=1, help='cut a ray where its winding steps by more than this')
    a = p.parse_args(argv)
    rows = crossings(a.surfaces, io.load_umbilicus(a.umbilicus), a.hand, a.dz, a.rays)
    rel, counts = collections(rows, a.dz, a.rays, a.max_step)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'relative_windings.json'), 'w') as f:
        json.dump(rel, f)
    print(json.dumps(counts))


if __name__ == '__main__':
    main()
