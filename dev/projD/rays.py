"""Ray order of foliation's written surfaces: along a ray from the axis the turn numbers must go up with the radius.

    python dev/projD/rays.py S PTS.npz Z OUT.npz

Every surface is sampled about 7 voxels apart. Samples in one ray (8 voxels of height, 1/720 of a turn) that have one number
and lie within 6 voxels of the next are one crossing. The heaviest set of crossings whose numbers rise strictly with radius
is kept; the others are flagged. A grid cell is flagged if most of its samples are. Development heights only. No reference is
used to flag; the reference points of PTS.npz only say afterwards how often a flagged cell was wrong."""

import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..', 'bench'), os.path.join(HERE, '..', '..'), HERE]
import points  # noqa: E402
import map as maps  # noqa: E402
from foliation import render  # noqa: E402

DZ, BINS, JOIN = 8, 720, 6.0


def samples(s, G):
    """ray, radius, number, surface, cell (flat) of every sample."""
    out = [[], [], [], [], []]
    for sid, (g, v, step, _, _) in enumerate(G):
        f = max(int(round(step / 7)), 1)
        a = np.where(np.isfinite(v)[..., None], g, -1e4)
        a[..., 0] = np.where(a[..., 0] < -1e3, -1, a[..., 0] + 100)
        X, there = render.upsample(a, f)
        i, j = np.nonzero(there)
        X = X[there]
        X[:, 0] -= 100
        ci = np.minimum((i + f // 2) // f, len(v) - 1)
        cj = np.minimum((j + f // 2) // f, v.shape[1] - 1)
        k = np.isfinite(v[ci, cj]) & (X[:, 0] >= 0) & (X[:, 0] < s.shape[0])
        X, ci, cj = X[k], ci[k], cj[k]
        ang = s.axis.turn(X)
        V = v[ci, cj] + points.wrap(ang - v[ci, cj])
        out[0].append(((X[:, 0] // DZ).astype(np.int64) * BINS + np.minimum(((ang + 0.5) * BINS).astype(np.int64), BINS - 1)).astype(np.int32))
        out[1].append(np.linalg.norm(s.axis.offset(X), axis=1).astype(np.float32))
        out[2].append(np.rint(V - ang).astype(np.int16))
        out[3].append(np.full(len(X), sid, np.int16))
        out[4].append((ci * v.shape[1] + cj).astype(np.int32))
    return [np.concatenate(x) for x in out]


def heaviest_rising(n, w):
    """Mask of the heaviest subsequence of n that rises strictly (quadratic; a ray has at most a few hundred crossings)."""
    best, prev = w.astype(np.float64).copy(), np.full(len(n), -1)
    for i in range(1, len(n)):
        u = np.nonzero(n[:i] < n[i])[0]
        if len(u):
            j = u[best[u].argmax()]
            best[i] += best[j]
            prev[i] = j
    keep = np.zeros(len(n), bool)
    i = int(best.argmax())
    while i >= 0:
        keep[i] = True
        i = prev[i]
    return keep


def flags(s, G):
    ray, r, n, sid, cell = samples(s, G)
    o = np.lexsort((r, n, ray))
    new = np.r_[True, (np.diff(ray[o]) != 0) | (np.diff(n[o]) != 0) | (np.diff(r[o]) > JOIN)]
    cross = np.cumsum(new) - 1
    first = np.nonzero(new)[0]
    w = np.diff(np.r_[first, len(o)])
    cray, cn, cr = ray[o][first], n[o][first].astype(np.int32), np.add.reduceat(r[o], first) / w
    q = np.lexsort((cr, cray))
    starts = np.r_[0, np.nonzero(np.diff(cray[q]))[0] + 1, len(q)]
    bad = np.zeros(len(first), bool)
    for a, b in zip(starts[:-1], starts[1:]):
        k = q[a:b]
        if not (np.diff(cn[k]) > 0).all():
            bad[k] = ~heaviest_rising(cn[k], w[k])
    sbad = np.zeros(len(o), bool)
    sbad[o] = bad[cross]
    size = [g.shape[0] * g.shape[1] for g, *_ in G]
    start = np.r_[0, np.cumsum(size)]
    at = start[sid] + cell
    total = np.bincount(at, minlength=start[-1])
    flag = np.bincount(at, sbad, start[-1]) > 0.5 * total
    print(f'  samples {len(o)}, crossings {len(first)}, flagged crossings {bad.sum()} ({100 * sbad.mean():.2f}% of samples)')
    return [flag[start[i] : start[i + 1]].reshape(G[i][0].shape[:2]) for i in range(len(G))]


def main():
    S, pts, z, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    s = points.scroll(S, z)
    G = list(points.grids('foliation', f'{S}/p4/out{z}', s))
    F = flags(s, G)
    t = dict(np.load(pts))
    on = t['on'] & np.isfinite(t['v'])
    a = maps.offsets(t, t['ours_W'], t['ours_near'], on)
    who = t['ours_who']
    flagged = np.zeros(len(a), bool)
    for sid, f in enumerate(F):
        m = who[:, 0] == sid
        flagged[m] = f[who[m, 1], who[m, 2]]
    g = on & np.isfinite(a)
    for name, k in (('flagged', g & flagged), ('not flagged', g & ~flagged)):
        print(f'  {name:12} reference points {k.sum():8d}, wrong {(a[k] != 0).sum():7d} ({100 * (a[k] != 0).mean():.2f}%)')
    np.savez(out, flagged=flagged)


if __name__ == '__main__':
    main()
