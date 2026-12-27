"""The slab-by-slab route for tall regions, on a synthetic spiral."""

import json
import os
import numpy as np
import pytest
from test_geometry import scroll
from foliation import io
from foliation.scroll import Scroll, load_points, main


def tall(tmp, hand=-1):
    a, c = scroll(n=(192, 160, 160), hand=hand)
    a[70:130, 100:112, 20:60] = 0
    np.save(tmp / 'a.npy', a)  # a hole across the seam between two slabs
    return str(tmp / 'a.npy'), a, c


def make(path, a, c, work, **k):
    return Scroll(path, (0, 0, 0), a.shape, c, str(work), tile=80, slab=64, workers=2, log=None, **k)


def test_slabs_are_solved_and_joined_as_one(tmp_path):
    path, a, c = tall(tmp_path)
    s = make(path, a, c, tmp_path / 'w')
    s.run()
    assert s.n == 3 and s.axis.hand == -1 and all(s.load('layers', k)['optimal'] for k in range(3))
    off = []
    for k in range(3):  # every patch of every slab has its true winding, up to one offset for all
        p, l, r = s.load('patches', k), s.load('layers', k), s.load('relations', k)
        u = l['use'] & (p['cnt'] > 30)
        off.append((l['x'] + r['turn'] - np.linalg.norm(s.axis.offset(p['C'].astype(float)), axis=1) / 12)[u])
    off = np.concatenate(off)
    one = np.rint(np.median(off))
    assert np.abs(off - one).max() < 0.25
    full = 0
    for n in s.turns():
        m = s.wrap(n, fill=30.0, min_area=1500.0)
        if m is None or not len(m[0]):
            continue
        V, T, ok, piece = m
        w = np.linalg.norm(s.axis.offset(V), axis=1) / 12 + one - s.axis.turn(V)
        w += np.where(w < n - 0.5, 1, 0) - np.where(w > n + 0.5, 1, 0)  # the last column lies across the cut
        assert np.abs(w - n)[ok > 0.5].max() < 0.3
        full += np.ptp(V[:, 0]) > 180 and piece.max() == 0  # one piece from bottom to top
    assert full >= 3


def test_an_interrupted_run_continues_and_other_regions_are_refused(tmp_path):
    path, a, c = tall(tmp_path)
    s = make(path, a, c, tmp_path / 'w')
    s.run()
    ref = [dict(s.load('surface', k)) for k in range(3)]
    for f in ('relations001.npz', 'layers002.npz', 'surface000.npz'):
        os.remove(tmp_path / 'w' / f)
    t = make(path, a, c, tmp_path / 'w')
    assert t.axis.hand == -1
    t.run()
    for k in range(3):
        assert all(np.array_equal(v, t.load('surface', k)[n]) for n, v in ref[k].items())
    try:
        Scroll(path, (0, 0, 8), (192, 160, 152), c, str(tmp_path / 'w'), slab=64, log=None)
        assert False
    except ValueError:
        pass


def test_direction_of_winding_is_found_kept_and_not_guessed(tmp_path):
    for hand in (1, -1):
        d = tmp_path / str(hand)
        d.mkdir()
        path, a, c = tall(d, hand)
        s = make(path, a, c, d / 'w')
        s.extract()
        s.direction()
        assert s.axis.hand == hand and make(path, a, c, d / 'w').axis.hand == hand
        with pytest.raises(ValueError):
            make(path, a, c, d / 'w', hand=-hand)
    r = np.linalg.norm(np.mgrid[:128, :160, :160][1:] - 80.0, axis=0)  # closed rings: neither direction is right
    a = (np.abs(r / 12 - np.rint(r / 12)) < 0.12).astype(np.uint8) * 255
    np.save(tmp_path / 'r.npy', a)
    s = make(str(tmp_path / 'r.npy'), a, lambda z: np.stack([z, 0 * z + 80, 0 * z + 80], -1), tmp_path / 'r')
    s.extract()
    with pytest.raises(ValueError, match='--hand'):
        s.direction()


def test_command_line(tmp_path):
    path, a, c = tall(tmp_path)
    json.dump([list(map(float, c(float(z)))) for z in range(0, 193, 8)], open(tmp_path / 'axis.json', 'w'))
    main(
        [
            path,
            '--umbilicus',
            str(tmp_path / 'axis.json'),
            '--work',
            str(tmp_path / 'w'),
            '--out',
            str(tmp_path / 'o'),
            '--workers',
            '2',
            '--step',
            '8',
            '--min-area',
            '1500',
            '--fill',
            '30',
        ]
    )
    d = json.load(open(tmp_path / 'o' / 'turns.json'))
    assert (
        d['optimal'] and len(d['pieces']) >= 4 and all(p['iso10'] > 0.9 for p in d['pieces'] if p['area_vox2'] > 30000)
    ), [(p['name'], p['iso10']) for p in d['pieces']]
    g, meta = io.read_tifxyz(str(tmp_path / 'o' / max(d['pieces'], key=lambda p: p['area_vox2'])['name']))
    k = g[..., 0] >= 0
    r = np.linalg.norm(g[k][:, 1:] - c(g[k][:, 0].astype(float))[:, 1:], axis=1) / 12
    assert k.mean() > 0.8 and np.ptp(g[k][:, 0]) > 165 and r.max() - r.min() < 1.4  # one turn, over the whole height


def test_hand_placed_points_bridge_what_the_prediction_lacks(tmp_path):
    """Two wraps are missing all around, so nothing says how many. Four points across the hole do."""
    a, c = scroll(n=(64, 160, 160), hand=1)
    r = np.linalg.norm(
        np.stack(np.meshgrid(*map(np.arange, a.shape), indexing='ij'), -1)[..., 1:]
        - c(np.arange(64.0))[:, None, None, 1:],
        axis=-1,
    )
    a[(r > 30) & (r < 57)] = 0
    np.save(tmp_path / 'a.npy', a)

    def share(s):
        p, l, q = s.load('patches', 0), s.load('layers', 0), s.load('relations', 0)
        e = np.rint(l['x'] + q['turn'] - np.linalg.norm(s.axis.offset(p['C'].astype(float)), axis=1) / 12)[
            l['use'] & (p['cnt'] > 30)
        ]
        return np.unique(e, return_counts=True)[1].max() / len(e)

    s = make(str(tmp_path / 'a.npy'), a, c, tmp_path / 'w', hand=1)
    [f() for f in (s.extract, s.relations, s.solve)]
    assert share(s) < 0.9
    p, q = s.load('patches', 0), s.load('relations', 0)
    C = p['C'].astype(float)
    R = np.linalg.norm(s.axis.offset(C), axis=1)
    w = np.rint(R / 12 - q['turn'])
    rng = np.random.default_rng(0)
    pts = {}
    for n in range(4):
        t = rng.random() * 0.8 + 0.1
        ray = lambda m: np.nonzero(m & (np.abs(q['turn'] % 1 - t) < 0.05) & (p['cnt'] > 30))[0][0]
        i, j = ray(R < 28), ray(R > 60)
        pts[str(n)] = dict(
            points={str(k): dict(p=C[v][::-1].tolist(), wind_a=float(w[v])) for k, v in ((1, i), (2, j))}
        )
    json.dump(dict(collections=pts), open(tmp_path / 'p.json', 'w'))
    s = make(str(tmp_path / 'a.npy'), a, c, tmp_path / 'w', points=load_points(str(tmp_path / 'p.json')))
    s.solve()
    assert share(s) == 1 and s.load('layers', 0)['optimal']


def test_a_triangle_between_two_wraps_does_not_close_a_turn_into_a_ring(tmp_path):
    path, a, c = tall(tmp_path)
    s = make(path, a, c, tmp_path / 'w')
    s.run()
    d = dict(s.load('surface', 1))
    n = int(d['first']) + 1
    q, ref = 1, s.wrap(n, fill=30.0, min_area=1500.0)
    start = lambda j: d['vat'][j] + np.nonzero(s.axis.turn(d['V'][d['vat'][j] : d['vat'][j + 1]]) < -0.45)[0][:2]
    bad = np.array([[start(q)[0], *start(q + 1)]], d['T'].dtype)  # turn n to turn n + 1 at the same angle
    d['T'] = np.concatenate([d['T'][: d['tat'][q + 1]], bad, d['T'][d['tat'][q + 1] :]])
    d['tat'] = d['tat'] + (np.arange(len(d['tat'])) > q)
    s.save('surface001.npz', **d)
    got = s.wrap(n, fill=30.0, min_area=1500.0)
    assert all(np.array_equal(u, v) for u, v in zip(ref, got))


def test_changed_threshold_invalidates_cached_layers(tmp_path):
    path, a, c = tall(tmp_path)
    s = make(path, a, c, tmp_path / 'work', hand=-1)
    s.extract()
    s.relations()
    s.solve(min_points=1)
    assert any(s.load('layers', k)['use'].any() for k in range(s.n))
    s.solve(min_points=10**9)
    assert not any(s.load('layers', k)['use'].any() for k in range(s.n))
