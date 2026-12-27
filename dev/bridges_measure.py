"""How often is a bridge right, by length? Scoring only: the references never reach the walker or the solve.

    python dev/bridges_measure.py HEIGHT WORK ROOT OUT.npz      after dev/run.py HEIGHT WORK --root ROOT

Reference points are those of bench/papyrus.py on tiles that lie on papyrus. One end of a tie is matched to a hand-made segment
(height below 2.5, sideways below 6 voxels). At the other end the same segment, on the same wrap, is looked up: the tie is right
if that end lies within 3 voxels of it, wrong if 6 or more off, and not counted in between or where the segment does not reach."""

import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'bench')]
import numpy as np  # noqa: E402
import papyrus  # noqa: E402
import winding  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402
from foliation import bridges, graph, io  # noqa: E402
from foliation.scroll import _moved  # noqa: E402
from functools import partial  # noqa: E402

BOX = {8320: ((8320, 1216, 1792), (256, 4928, 5760)), 9984: ((9984, 1216, 1792), (256, 5248, 5888))}
wrap = winding.wrap
BINS = (0, 24, 40, 60, 80, 120)


class Judge:
    def __init__(s, root, origin, shape, axis):
        t = np.load(f'{root}/paris4/tiles_{"_".join(str(int(v)) for v in (*origin, *shape))}.npz')
        on = t['contrast'][t['tile']] > papyrus.CLEAR
        on &= np.isfinite(t['v'])
        s.P, s.v, s.h, tile = t['P'][on], t['v'][on], t['h'][on], t['tile'][on]
        s.axis = axis
        s.N = np.zeros_like(s.P)
        for u in np.unique(tile):
            k = np.nonzero(tile == u)[0]
            Q = s.P[k]
            _, nb = cKDTree(Q).query(Q, k=min(10, len(Q)))
            D = Q[nb] - Q[nb].mean(1, keepdims=True)
            s.N[k] = np.linalg.eigh(np.einsum('abi,abj->aij', D, D))[1][:, :, 0]
        s.tree = cKDTree(s.P)

    def one(s, A, B):
        """1 right, 0 wrong, -1 not judged, for ties from points A to points B."""
        out = np.full(len(A), -1, np.int8)
        d, q = s.tree.query(A, k=24, distance_upper_bound=12, workers=-1)
        ta, tb = s.axis.turn(A), s.axis.turn(B)
        far = s.tree.query_ball_point(B, 30, workers=-1)
        for a in range(len(A)):
            r = q[a][np.isfinite(d[a])]
            if not len(r):
                continue
            D = A[a] - s.P[r]
            h = np.abs((D * s.N[r]).sum(1))
            lat = np.sqrt(np.maximum((D * D).sum(1) - h * h, 0))
            ok = (h < 2.5) & (lat < 6)
            if not ok.any():
                continue
            c = r[ok][np.argmin(h[ok] + 0.2 * lat[ok])]
            V = s.v[c] + wrap(ta[a] - s.v[c])
            n = np.asarray(far[a], int)
            if not len(n):
                continue
            n = n[s.h[n] == s.h[c]]
            want = V + wrap(tb[a] - ta[a])
            n = n[np.abs(s.v[n] - want - wrap(s.axis.turn(s.P[n]) - tb[a])) < 0.5]
            if not len(n):
                continue
            D = B[a] - s.P[n]
            b = np.argmin((D * D).sum(1))
            h = abs((D[b] * s.N[n[b]]).sum())
            if np.sqrt(max((D[b] * D[b]).sum() - h * h, 0)) >= 6:
                continue
            out[a] = 1 if h < 3 else 0 if h >= 6 else -1
        return out

    def __call__(s, A, B):
        r = s.one(A, B)
        k = r < 0
        r[k] = s.one(B[k], A[k])
        return r


def table(name, L, r, keep=None):
    keep = np.ones(len(L), bool) if keep is None else keep
    out = []
    for lo, hi in zip(BINS[:-1], BINS[1:]):
        k = keep & (L >= lo) & (L < hi) & (r >= 0)
        out.append(f'{lo:3d}-{hi:<3d} {r[k].mean():.3f} ({k.sum()})' if k.sum() else f'{lo:3d}-{hi:<3d}   -   (0)')
    print(f'{name:44s}', ' | '.join(out), flush=True)


def load(work, height):
    origin, shape = BOX[height]
    p = np.load(f'{work}/patches000.npz')
    r = np.load(f'{work}/relations000.npz')
    C, N, cnt = p['C'].astype(np.float64), p['N'].astype(np.float64), p['cnt'].astype(np.float64)
    c = (r['cik'] == 0) & (r['cjk'] == 0)
    gap = c & r['bridge']
    c &= ~r['bridge']
    q = (r['sik'] == 0) & (r['sjk'] == 0)
    return (
        C,
        N,
        cnt,
        (r['ci'][c], r['cj'][c]),
        (r['si'][q], r['sj'][q], r['sd'][q].astype(np.float64)),
        (r['ci'][gap], r['cj'][gap]),
    )


def main():
    height, work, root, out = int(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
    origin, shape = BOX[height]
    centre = io.load_umbilicus(f'{root}/paris4/umbilicus.json')
    axis = graph.Axis(partial(_moved, centre, np.array(origin)), 1)
    judge = Judge(root, origin, shape, axis)
    C, N, cnt, contacts, stacks, gaps = load(work, height)
    t0 = time.time()
    lo, hi = np.array(origin) - 16, np.array(origin) + np.array(shape) + 16
    field = bridges.Normals(lo, hi)
    start = np.zeros(len(C), bool)
    d, _ = judge.tree.query(C, distance_upper_bound=8, workers=-1)
    start[np.isfinite(d)] = True
    b = bridges.walk(C, N, cnt, 8, contacts, stacks, field, origin, start)
    print(f'walk: {int(b.pop("walked")[0])} starts, {len(b["i"])} arrivals, {time.time() - t0:.0f} s', flush=True)
    b['right'] = judge(C[b['i']], C[b['j']])
    L, r = b['chord'], b['right']
    back = (b['side_back'] < 6) & (b['off_back'] < 4)
    print('median pitch at candidates %.1f' % np.median(b['pitch']))

    for name, k in (('arrivals', np.ones(len(L), bool)), ('returns', back)):
        print(f'judged share of {name}:', ' | '.join(
            f'{lo}-{hi} {(r[k & (L >= lo) & (L < hi)] >= 0).mean():.3f} of {(k & (L >= lo) & (L < hi)).sum()}'
            for lo, hi in zip(BINS[:-1], BINS[1:])))
    # the judge itself: the far end moved one wrap along its normal must come out wrong
    k = np.nonzero(back & (r == 1) & (L >= 24))[0]
    for sign in (1, -1):
        w = judge(C[b['i'][k]], C[b['j'][k]] + sign * b['pitch'][k, None] * N[b['j'][k]])
        print('moved one wrap (%+d): right %.3f of %d judged, from %d right ties' % (sign, w[w >= 0].mean(), (w >= 0).sum(), len(k)))

    # calibration: what the solve already uses, judged the same way
    rng = np.random.default_rng(0)
    for name, (i, j) in (('contacts (sample)', contacts), ('existing straight gap edges', gaps)):
        k = np.nonzero(start[i])[0]
        k = rng.choice(k, min(len(k), 200000), replace=False)
        table(name, np.linalg.norm(C[i[k]] - C[j[k]], axis=1), judge(C[i[k]], C[j[k]]))

    table('walk: every arrival', L, r)
    table('walk: returns', L, r, back)
    small = lambda f: (b['off'] < f * b['pitch']) & (b['off_back'] < f * b['pitch'])
    for f in (0.3, 0.2, 0.1):
        table(f'returns, height < {f} pitch', L, r, back & small(f))
    for f in (0.2, 0.1):
        k = back & small(f) & b['facing']
        table(f'+ facing, height < {f} pitch', L, r, k)
        table(f'+ facing + no stack, height < {f} pitch', L, r, k & ~b['stacked'])
    k = back & small(0.1) & b['facing'] & ~b['stacked'] & (b['cos'] > 0.95) & (b['side_back'] < 3)
    table('+ cos > 0.95, back within 3 sideways', L, r, k)
    s = bridges.walk(C, N, cnt, 8, contacts, stacks, field, origin, start, straight=True)
    s.pop('walked')
    Ls, rs = s['chord'], judge(C[s['i']], C[s['j']])
    k = (s['side_back'] < 6) & (s['off_back'] < 4)
    table('control, straight line: returns', Ls, rs, k)
    for f in (0.2, 0.1):
        table(f'control, straight: + facing, height < {f} pitch', Ls, rs,
              k & s['facing'] & (s['off'] < f * s['pitch']) & (s['off_back'] < f * s['pitch']))
    np.savez(out, start=np.nonzero(start)[0], **b)
    print('%d s' % (time.time() - t0))


if __name__ == '__main__':
    main()
