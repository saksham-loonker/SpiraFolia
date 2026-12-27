"""Method C, first step: does recto level 1 (4.8 um) separate wraps that m7 and recto level 2 (9.6 um) show as one?

    python dev/measure_fine.py HEIGHT WORK [--root ROOT] [--most N]

WORK is a finished baseline run of dev/run.py. This is a diagnostic only: it looks at the hand-made segments to choose the
places it counts, so nothing from it may go into the solver. Places (on papyrus, as in bench/papyrus.py):
  right / wrong / missing: points of the hand-made segments by what the baseline says there, drawn by tile weight,
  close: random patches that have a patch of another wrap (baseline numbers) within 8 voxels along the normal.
Along the normal, from -10 to 10 voxels, the three predictions are read and their bands counted."""

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'bench'), HERE]
import numpy as np  # noqa: E402
import papyrus  # noqa: E402
import winding as w  # noqa: E402
import run  # noqa: E402
from foliation import io  # noqa: E402
from foliation.scroll import Scroll  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

STEP = 0.25
T = np.arange(-10, 10 + STEP / 2, STEP)


def segment_places(folder, s, most, rng):
    """right / wrong / missing places with normals. The tiles are drawn exactly as papyrus.tiles draws them."""
    t = papyrus.tiles(folder, s)
    on = t['contrast'][t['tile']] > papyrus.CLEAR
    N = []
    for name in w.HAND:
        g = papyrus.segment(folder, name, s)
        if g is None:
            continue
        A, Nn, v, inner = g
        one = []
        for i in range(0, A.shape[0], papyrus.SIDE):
            for j in range(0, A.shape[1], papyrus.SIDE):
                q = (slice(i, i + papyrus.SIDE), slice(j, j + papyrus.SIDE))
                if inner[q].sum() > 150:
                    one.append((A[q][inner[q]], Nn[q][inner[q]]))
        if len(one) > papyrus.MOST:
            one = [one[k] for k in np.random.default_rng(0).choice(len(one), papyrus.MOST, False)]
        N += one
    assert np.allclose(np.concatenate([p for p, _ in N]), t['P']), 'tiles not reproduced'
    N = np.concatenate([n for _, n in N])
    W, _, near = w.Solved(s)(t['P'])
    cls = np.full(len(on), '', dtype='<U8')
    for h in np.unique(t['h']):
        here = on & (t['h'] == h) & np.isfinite(t['v'])
        g = here & near
        if g.sum() < 300:
            continue
        d = np.rint(W[g] - t['v'][g]).astype(int)
        u, c = np.unique(d, return_counts=True)
        cls[g] = np.where(d == u[c.argmax()], 'right', 'wrong')
        cls[here & ~near] = 'missing'
    total = {k: float(t['weight'][cls == k].sum()) for k in ('right', 'wrong', 'missing')}
    out = {}
    for k in total:
        i = np.nonzero(cls == k)[0]
        p = t['weight'][i] / t['weight'][i].sum()
        i = rng.choice(i, min(most, len(i)), False, p=p)
        out[k] = (t['P'][i], N[i])
    return out, {k: v / sum(total.values()) for k, v in total.items()}


def close_places(s, most, rng):
    """Patches with a patch of another wrap within 8 voxels along the normal (3 voxels sideways at most)."""
    p, l, r = (s.load(k, 0) for k in ('patches', 'layers', 'relations'))
    C, N, n = p['C'], p['N'], l['x'] + r['turn']
    tree = cKDTree(C)
    i = rng.choice(len(C), min(30 * most, len(C)), False)
    d, j = tree.query(C[i], k=24, distance_upper_bound=8.5, workers=4)
    ok = np.isfinite(d)
    j = np.where(ok, j, 0)
    D = C[j] - C[i][:, None]
    off = np.abs(np.einsum('abc,ac->ab', D, N[i]))
    lat = np.sqrt(np.maximum((D**2).sum(-1) - off**2, 0))
    ok &= (off >= 2) & (off < 8) & (lat < 3) & (np.abs(np.einsum('ac,abc->ab', N[i], N[j])) > 0.8)
    ok &= np.abs(np.rint(n[j] - n[i][:, None])) >= 1
    has = ok.any(1)
    share = float(has.mean())
    k = i[has][:most]
    return (C[k].astype(float), N[k].astype(float)), share


def sample(path, level, factor, Q):
    """Foreground of a volume at points Q (region voxels, absolute), one chunk at a time."""
    V = io.Volume(path, level)
    at = np.floor(factor * Q + (factor - 1)).astype(np.int64) if factor > 1 else np.rint(Q).astype(np.int64)
    ch = np.array(V.a.chunks)
    size = np.array(V.a.shape)
    at = np.clip(at, 0, size - 1)
    key = at // ch
    u, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    order = np.argsort(inv, kind='stable')
    cut = np.r_[0, np.cumsum(np.bincount(inv))]
    out = np.zeros(len(at), bool)

    def one(c):
        m = order[cut[c] : cut[c + 1]]
        lo = at[m].min(0)
        hi = at[m].max(0) + 1
        box = V.a[tuple(slice(a, b) for a, b in zip(lo, hi))]
        out[m] = box[tuple((at[m] - lo).T)] > 0

    with ThreadPoolExecutor(6) as ex:
        list(ex.map(one, range(len(u))))
    return out


def runs(b, gap, least):
    """Bands of a binary profile as (first, last) sample; gaps shorter than `gap` samples are closed, bands under `least` dropped."""
    i = np.nonzero(b)[0]
    if not len(i):
        return []
    cut = np.nonzero(np.diff(i) > gap)[0]
    a, z = i[np.r_[0, cut + 1]], i[np.r_[cut, len(i) - 1]]
    return [(int(p), int(q)) for p, q in zip(a, z) if q - p + 1 >= least]


def count(M, R2, R1):
    """Per place: what each prediction shows around the m7 band at the centre."""
    centre = len(T) // 2
    out = dict.fromkeys(
        (
            'm7 has no band within 2 voxels',
            '... of those, level 1 has one there',
            '... of those, level 2 has one there',
            'm7 band',
            'level 2 shows 0 in it',
            'level 2 shows 1 in it',
            'level 2 shows 2+ in it',
            'level 1 shows 2+ where level 2 shows at most 1',
            'the same, gap of 1 voxel and centres 3 apart',
            'level 1 shows 2+ where level 2 shows at most 1, no filtering',
        ),
        0,
    )
    widths = []
    thick = np.zeros(3)  # m7 bands of 6 voxels and more: their number, those level 2 splits, those only level 1 splits
    for m, a, b in zip(M, R2, R1):
        mm = runs(m, 2, 3)
        dist = [max(p - centre, centre - q, 0) * STEP for p, q in mm]
        if not mm or min(dist) > 2:
            out['m7 has no band within 2 voxels'] += 1
            for name, v in (('1', b), ('2', a)):
                out[f'... of those, level {name} has one there'] += bool(v[centre - 8 : centre + 9].any())
            continue
        p, q = mm[int(np.argmin(dist))]
        out['m7 band'] += 1
        widths.append((q - p + 1) * STEP)
        inside = lambda r: [x for x in r if x[1] >= p - 4 and x[0] <= q + 4]
        n2 = len(inside(runs(a, 2, 3)))
        out['level 2 shows %s in it' % ('0', '1', '2+')[min(n2, 2)]] += 1
        fine = inside(runs(b, 2, 3))
        if widths[-1] >= 6:
            thick += 1, n2 >= 2, len(fine) >= 2 and n2 <= 1
        loose = len(inside(runs(b, 1, 1))) >= 2 and len(inside(runs(a, 1, 1))) <= 1
        out['level 1 shows 2+ where level 2 shows at most 1, no filtering'] += loose
        if len(fine) >= 2 and n2 <= 1:
            out['level 1 shows 2+ where level 2 shows at most 1'] += 1
            wide = inside(runs(b, 4, 3))
            c = [(x + y) / 2 * STEP for x, y in wide]
            out['the same, gap of 1 voxel and centres 3 apart'] += len(c) >= 2 and c[-1] - c[0] >= 3
    n = len(M)
    r = {k: v / n for k, v in out.items()}
    for k in ('... of those, level 1 has one there', '... of those, level 2 has one there'):
        r[k] = out[k] / max(out['m7 has no band within 2 voxels'], 1)
    r['places'] = n
    r['m7 bands 6 voxels or wider'] = int(thick[0])
    r['... of those, level 2 shows 2+'] = float(thick[1] / max(thick[0], 1))
    r['... of those, only level 1 shows 2+'] = float(thick[2] / max(thick[0], 1))
    near = np.abs(T) <= 8
    for name, V in (('m7', M), ('level 2', R2), ('level 1', R1)):
        r[f'mean bands within 8 voxels, {name}'] = float(np.mean([len(runs(v[near], 2, 3)) for v in V]))
    r['m7 band width, quartiles'] = [float(v) for v in np.percentile(widths, (25, 50, 75))] if widths else []
    return r


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('height', type=int, choices=run.BOX)
    p.add_argument('work')
    p.add_argument('--root', default='data')
    p.add_argument('--most', type=int, default=3000)
    a = p.parse_args()
    folder = w.fetch(a.root)
    origin, shape = run.BOX[a.height]
    with open(f'{a.work}/region.json') as f:
        me = json.load(f)
    s = Scroll(
        me['path'],
        me['origin'],
        me['shape'],
        io.load_umbilicus(f'{folder}/umbilicus.json'),
        a.work,
        me['level'],
        second=me.get('second'),
        log=None,
    )
    assert me['origin'] == list(origin) and me['shape'] == [256, *shape[1:]]
    rng = np.random.default_rng(0)
    places, total = segment_places(folder, s, a.most, rng)
    places['close'], share = close_places(s, a.most, rng)
    out = dict(height=a.height, share_of_segment_points=total, share_of_patches_close=share, places={})
    for name, (P, N) in places.items():
        N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
        Q = (P[:, None] + T[None, :, None] * N[:, None] + np.asarray(origin)).reshape(-1, 3)
        V = [
            sample(path, level, f, Q).reshape(len(P), len(T))
            for path, level, f in ((run.M7, '0', 1), (run.RECTO, '2', 1), (run.RECTO, '1', 2))
        ]
        out['places'][name] = count(*V)
        # agreement of the two recto levels, as a check that they are read in the same coordinates
        out['places'][name]['recto levels agree'] = float((V[1] == V[2]).mean())
        print(name, json.dumps(out['places'][name]), flush=True)
    print('segment points:', total, 'patches with a close other wrap:', share)
    os.makedirs(f'{HERE}/results', exist_ok=True)
    with open(f'{HERE}/results/fine_z{a.height}.json', 'w') as f:
        json.dump(out, f, indent=1)


if __name__ == '__main__':
    main()
