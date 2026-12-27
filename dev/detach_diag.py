"""What detach.find marks in a finished run (baseline or not), and whether wrong numbers lie there. Changes nothing.

    python dev/detach_diag.py HEIGHT WORK OPTIONS [OPTIONS ...]      options as in FOLIATION_DETACH; ROOT is ../data

The references are used for scoring only: a point of a hand-made segment on papyrus is wrong if its number differs from
the segment's most common offset."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'bench'), HERE]
import numpy as np  # noqa: E402
import papyrus  # noqa: E402
import winding  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402
from foliation import detach, io  # noqa: E402
from foliation.scroll import Scroll  # noqa: E402


def main():
    height, work = int(sys.argv[1]), sys.argv[2]
    with open(f'{work}/region.json') as f:
        m = json.load(f)
    folder = winding.fetch(os.path.join(HERE, '..', '..', 'data'))
    s = Scroll(
        m['path'],
        m['origin'],
        m['shape'],
        io.load_umbilicus(f'{folder}/umbilicus.json'),
        work,
        hand=1,
        second=m.get('second'),
        log=None,
    )
    assert s.origin[0] == height and s.n == 1
    p, r, l = s.load('patches', 0), s.load('relations', 0), s.load('layers', 0)
    C, cnt = p['C'].astype(np.float64), p['cnt'].astype(np.float64)
    x, q = l['x'].astype(np.int64), l['sheet'].astype(np.int64)
    stack = [r[n].astype(np.int64) for n in ('si', 'sj')] + [r['sw'], r['sd'], r['sc'].astype(np.int64)]
    cont = [r[n] for n in ('ci', 'cj', 'cw', 'cd')]

    t = papyrus.tiles(folder, s)
    on = t['contrast'][t['tile']] > papyrus.CLEAR
    W, S, near = winding.Solved(s)(t['P'])
    use = on & near & np.isfinite(t['v'])
    wrong = np.zeros(len(W), bool)
    for h in np.unique(t['h']):
        g = use & (t['h'] == h)
        if g.sum() < 300:
            use &= t['h'] != h
            continue
        d = np.rint(W[g] - t['v'][g]).astype(int)
        u, c = np.unique(d, return_counts=True)
        wrong[g] = d != u[c.argmax()]
    w = t['weight'] * use
    rate = lambda k: (float((w * wrong * k).sum() / max((w * k).sum(), 1e-9)), int((use & k).sum()))
    print('points scored %d, wrong share %.4f' % (use.sum(), rate(True)[0]))

    P = t['P']
    radius = lambda Q: np.linalg.norm(s.axis.offset(Q), axis=1)
    for text in sys.argv[3:]:
        o = detach.options(text)
        strip, info = detach.find(C, cnt, q, x, stack, cont, o)
        print(f'\n{text}: {info}')
        if not strip.any():
            continue
        K = np.nonzero(strip[q])[0]
        print('  patches in strips %d (%.3f%% of points)' % (len(K), 100 * cnt[K].sum() / cnt.sum()))
        on_strip = strip[S]
        print('  on a strip:          wrong %.4f of %d points' % rate(on_strip))
        d, j = cKDTree(C[K]).query(P, distance_upper_bound=60, workers=-1)
        j = np.minimum(j, len(K) - 1)
        out = radius(P) > radius(C[K][j])
        for name, k in (
            ('within 20 voxels', d < 20),
            ('within 60, outside', np.isfinite(d) & out & ~on_strip),
            ('within 60, inside', np.isfinite(d) & ~out & ~on_strip),
            ('further than 60', ~np.isfinite(d)),
        ):
            print('  %-20s wrong %.4f of %d points' % (name + ':', *rate(k)))
        print('  share of all wrong points within 20 voxels of a strip: %.4f, of right ones: %.4f' % (
            (w * wrong * (d < 20)).sum() / (w * wrong).sum(), (w * ~wrong * (d < 20)).sum() / (w * ~wrong).sum()))


if __name__ == '__main__':
    main()
