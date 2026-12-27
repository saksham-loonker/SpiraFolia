"""Where is sheetwalk right and foliation wrong? Reads the files of points.py. Development heights only.

    python dev/projD/map.py S PTS8320.npz PTS9984.npz FIGDIR

"Right" is that of bench/surfaces.py: the nearest surface within 3 voxels has the right number, one offset per hand-made
segment and program, chosen on the clear-papyrus points (segments with fewer than 300 such points covered are left out, as
in papyrus.shares). Counts below are numbers of reference points, unweighted, unless they say "weighted"."""

import json
import os
import sys
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..', 'bench'), os.path.join(HERE, '..', '..'), HERE]
import papyrus  # noqa: E402
import winding  # noqa: E402
import points  # noqa: E402


def offsets(t, W, near, k):
    """Error of every point in whole turns (nan: not covered or segment not scored)."""
    e = np.full(len(W), np.nan)
    for h in np.unique(t['h']):
        g = k & (t['h'] == h) & near
        if g.sum() < 300:
            continue
        d = np.rint(W[g] - t['v'][g])
        u, c = np.unique(d, return_counts=True)
        m = (t['h'] == h) & near & np.isfinite(t['v'])
        e[m] = np.rint(W[m] - t['v'][m]) - u[c.argmax()]
    return e


def sample_pairs(t, on, n=4000000):
    """The pairs of papyrus.pairs, as indices into the points (same random numbers in the same order)."""
    k = on & np.isfinite(t['v'])
    P, h = t['P'][k], t['h'][k]
    r = np.random.default_rng(0)
    tree, A, B = cKDTree(np.c_[P, h * 1e5]), [], []
    for d in (40, 150, 400):
        i = r.choice(len(P), min(60000, len(P)), False)
        g, j = tree.query(
            np.c_[P[i] + r.normal(size=(len(i), 3)) * d / 1.7, h[i] * 1e5], distance_upper_bound=30, workers=2
        )
        A.append(i[np.isfinite(g)])
        B.append(j[np.isfinite(g)])
    c, o = np.bincount(h), np.argsort(h, kind='stable')
    i = r.integers(len(P), size=n)
    A.append(i)
    B.append(o[((np.cumsum(c) - c)[h[i]] + r.random(n) * c[h[i]]).astype(int)])
    A, B = np.concatenate(A), np.concatenate(B)
    at = np.nonzero(k)[0]
    return at[A], at[B]


def table(title, bins, names, both, a, b):
    print(f'\n{title}\n  {"bin":34} {"both covered":>12} {"ours wrong":>11} {"of which sheetwalk right":>24} {"sheetwalk wrong":>16} {"of which ours right":>20}')
    for i, name in enumerate(names):
        g = both & (bins == i)
        if g.sum():
            wa, wb = g & (a != 0), g & (b != 0)
            print(f'  {name:34} {g.sum():12d} {wa.sum():11d} {(wa & (b == 0)).sum():24d} {wb.sum():16d} {(wb & (a == 0)).sum():20d}')


def main():
    S, files, figs = sys.argv[1], sys.argv[2:4], sys.argv[4]
    os.makedirs(figs, exist_ok=True)
    import matplotlib

    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    for z, f in zip((8320, 9984), files):
        t = dict(np.load(f))
        s = points.scroll(S, z)
        on = t['on'] & np.isfinite(t['v'])
        a = offsets(t, t['ours_W'], t['ours_near'], on)
        b = offsets(t, t['sw_W'], t['sw_near'], on)
        ha, hb = np.isfinite(a), np.isfinite(b)
        both = on & ha & hb
        info = json.loads(str(t['ours_info']))
        sid = t['ours_who'][:, 0]
        piece = np.array([int(q['name'].rsplit('_', 1)[1]) for q in info] + [-1])[sid]
        turn = np.array([q['turn'] for q in info] + [-1])[sid]
        print(f'\n================ z {z} ================')
        print(f'clear-papyrus points: {on.sum()}; covered and scored: ours {(on & ha).sum()}, sheetwalk {(on & hb).sum()}, both {both.sum()}')
        for name, m in (
            ('both right', both & (a == 0) & (b == 0)),
            ('ours wrong, sheetwalk right', both & (a != 0) & (b == 0)),
            ('ours right, sheetwalk wrong', both & (a == 0) & (b != 0)),
            ('both wrong', both & (a != 0) & (b != 0)),
            ('ours not covered, sheetwalk right', on & ~ha & hb & (b == 0)),
            ('sheetwalk not covered, ours right', on & ~hb & ha & (a == 0)),
        ):
            print(f'  {name:36} {m.sum():9d}   weighted share of clear papyrus {100 * t["weight"][m].sum() / t["weight"][on].sum():.2f}%')
        w = both & (a != 0) & (b != 0)
        if w.sum():
            off = np.rint((t['ours_W'] - t['sw_W'])[both])
            u, c = np.unique(off, return_counts=True)
            same = np.rint(t['ours_W'] - t['sw_W']) == u[c.argmax()]
            print(f'  of the both-wrong points, ours and sheetwalk give the same number at {(w & same).sum()} (reference suspect or a shared error)')
        rad = np.linalg.norm(s.axis.offset(t['P']), axis=1)
        ang = s.axis.turn(t['P'])
        table('by radius from the axis (voxels of 9.6 um)', np.minimum(rad // 400, 7).astype(int),
              [f'{400 * i}..{400 * i + 400}' for i in range(7)] + ['2800 up'], both, a, b)
        table('by our turn number', np.clip(turn // 20, 0, 7), [f'turns {20 * i}..{20 * i + 19}' for i in range(8)], both, a, b)
        table('by slab', (t['P'][:, 0] // 256).astype(int), ['slab 0 (bottom)', 'slab 1', 'slab 2'], both, a, b)
        table('by angle around the axis (eighths, from axis.turn -0.5)', np.minimum(((ang + 0.5) * 8).astype(int), 7),
              [f'sector {i}' for i in range(8)], both, a, b)
        table('by hand-made segment', t['h'], winding.HAND, both, a, b)
        hole = t['ours_hole']
        table('by distance on our surface to the nearest bridged cell (support < 0.5)',
              np.digitize(np.nan_to_num(hole, nan=1e9), [1, 41, 101, 301]),
              ['on a bridged cell', '1..40 voxels', '41..100', '101..300', 'over 300 / none'], both, a, b)
        table('by distance to the edge of our surface', np.digitize(np.nan_to_num(t['ours_edge']), [41, 101, 301]),
              ['up to 40 voxels', '41..100', '101..300', 'over 300'], both, a, b)
        table('by our piece', np.clip(piece, 0, 2), ['largest piece (_0)', 'piece _1', 'piece _2 and higher'], both, a, b)

        # what our wrong points sit on
        n = len(info)
        have = on & ha
        tot = np.bincount(sid[have], minlength=n)
        bad = np.bincount(sid[have], a[have] != 0, n)
        frac = bad / np.maximum(tot, 1)
        lost = both & (a != 0) & (b == 0)
        print('\nthe surfaces that carry "ours wrong, sheetwalk right" points, by the share of the surface\'s reference points that are wrong')
        for name, lo, hi in (('most of the piece is off (80% up)', 0.8, 1.01), ('part off (20 to 80%)', 0.2, 0.8), ('a small part off (below 20%)', 0.0, 0.2)):
            q = lost & (frac[sid] >= lo) & (frac[sid] < hi)
            print(f'  {name:36} points {q.sum():7d}, surfaces {len(np.unique(sid[q])):4d}, of those smaller pieces {len({i for i in np.unique(sid[q]) if not info[i]["name"].endswith("_0")}):4d}')
        u, c = np.unique(a[lost], return_counts=True)
        print('  error in turns (ours - reference):', {int(x): int(y) for x, y in zip(u, c)})
        print('  surfaces with the most such points: name, lost points, reference points, wrong, offsets, bridged share of the surface')
        cnt = np.bincount(sid[lost], minlength=n)
        for i in np.argsort(-cnt)[:15]:
            if cnt[i]:
                u, c = np.unique(a[have & (sid == i)], return_counts=True)
                segs = {winding.HAND[h][-18:] for h in np.unique(t['h'][lost & (sid == i)])}
                print(f'    {info[i]["name"]:9} {cnt[i]:6d} {tot[i]:7d} {int(bad[i]):7d} { {int(x): int(y) for x, y in zip(u, c)} } {info[i].get("bridged", 0):.2f} {sorted(segs)}')

        # pairs
        A, B = sample_pairs(t, t['on'])
        P, v = t['P'], t['v']
        d, dv = np.linalg.norm(P[A] - P[B], axis=1), np.abs(v[A] - v[B])
        e = {k: np.where(t[k + '_near'], np.rint(t[k + '_W'] - np.nan_to_num(v)), np.nan) for k in ('ours', 'sw')}
        joint = np.isfinite(e['ours'][A]) & np.isfinite(e['ours'][B]) & np.isfinite(e['sw'][A]) & np.isfinite(e['sw'][B])
        print('\npairs (points of one segment, both on clear papyrus, covered by both programs at both ends)')
        for name, (lo_d, hi_d, lo, hi) in papyrus.KINDS.items():
            g = joint & (d > lo_d) & (d < hi_d) & (dv >= lo) & (dv < hi)
            wa, wb = e['ours'][A] != e['ours'][B], e['sw'][A] != e['sw'][B]
            m = g & wa & ~wb
            print(f'  {name}: {g.sum()} pairs; ours wrong {(g & wa).sum()}, sheetwalk wrong {(g & wb).sum()}, ours wrong and sheetwalk right {m.sum()}, the reverse {(g & wb & ~wa).sum()}')
            if name.startswith(('two', 'next')) and m.sum():
                I, J = A[m], B[m]
                same = sid[I] == sid[J]
                # which end is off, by the segment's offset
                x, y = np.nan_to_num(a[I], nan=99), np.nan_to_num(a[J], nan=99)
                endI = np.where(x != 0, sid[I], sid[J])
                whole = frac[endI] >= 0.8
                small = (piece[I] > 0) | (piece[J] > 0)
                hole_ = (np.nan_to_num(hole[I], nan=1e9) <= 40) | (np.nan_to_num(hole[J], nan=1e9) <= 40)
                diff = np.abs(np.rint(t['ours_W'][I] - t['ours_W'][J]))
                ref = np.abs(np.rint(v[I] - v[J]))
                print(f'      both ends on one surface (slip inside a piece) {same.sum()}; on two surfaces {(~same).sum()}: '
                      f'the wrong end is on a piece that is mostly off {(~same & whole).sum()}, on a piece that is mostly right {(~same & ~whole).sum()}')
                print(f'      an end on a smaller piece {small.sum()}; an end within 40 voxels of a bridged cell {hole_.sum()}; '
                      f'our difference too small (a sheet lost between) {(diff < ref).sum()}, too large (a sheet added) {(diff > ref).sum()}, equal size wrong sign {(diff == ref).sum()}')

        # figure: the middle slab, a cross-section
        mid = on & ((t['P'][:, 0] // 256).astype(int) == 1)
        Y = t['P']
        fig, ax = plt.subplots(figsize=(11, 10))
        for name, m, col, size in (
            ('both right', mid & (a == 0) & (b == 0), '#c8c8c8', 0.3),
            ('not covered by one of them', mid & ~(ha & hb), '#efe3c0', 0.3),
            ('both wrong', mid & ha & hb & (a != 0) & (b != 0), '#333333', 0.8),
            ('ours right, sheetwalk wrong', mid & ha & hb & (a == 0) & (b != 0), '#0072B2', 0.8),
            ('ours wrong, sheetwalk right', mid & ha & hb & (a != 0) & (b == 0), '#D55E00', 0.8),
        ):
            ax.scatter(Y[m, 2], Y[m, 1], s=size, c=col, marker='.', linewidths=0, label=f'{name} ({m.sum()})', rasterized=True)
        ax.set_aspect('equal')
        ax.invert_yaxis()
        ax.legend(markerscale=8, loc='upper right', fontsize=8)
        ax.set_title(f'Scroll 1, z {z + 256}..{z + 512} (middle slab): points of the hand-made segments on clear papyrus')
        ax.set_xlabel('x, voxels of 9.6 um from the region origin')
        ax.set_ylabel('y')
        fig.savefig(f'{figs}/disagree_z{z}.png', dpi=130, bbox_inches='tight')
        plt.close(fig)


if __name__ == '__main__':
    main()
