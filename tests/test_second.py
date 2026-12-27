"""A second surface prediction that fills in what the first one misses, and which side of a sheet faces out."""

import numpy as np
from test_fibres import share, torn
from foliation import graph, pipeline
from foliation.scroll import Scroll


def test_the_second_prediction_counts_only_where_the_first_has_nothing(tmp_path):
    a, b = np.zeros((40, 64, 40), np.uint8), np.zeros((40, 64, 40), np.uint8)
    a[:, 10:13] = 255
    b[:, 9:15] = 255  # the same sheet, thicker
    b[:, 18:20] = 255  # a detached layer next to it
    b[:, 40:44] = 255  # a sheet of its own
    np.save(tmp_path / 'a.npy', a)
    np.save(tmp_path / 'b.npy', b)
    R = lambda n, **k: pipeline.Region(str(tmp_path / n), (0, 0, 0), a.shape, **k)
    v = R('a.npy', second=R('b.npy'))((5, 0, 5), (30, 64, 30))
    assert v.shape == (25, 64, 25)
    assert (v[:, 10:13] == 1).all() and (v[:, 40:44] == 2).all()
    v[:, 10:13] = v[:, 40:44] = 0
    assert not v.any()


def test_missing_wraps_are_counted_with_the_second_prediction(tmp_path):
    a, c = torn((128, 160, 160))
    np.save(tmp_path / 'a.npy', a)
    from test_geometry import scroll

    np.save(tmp_path / 'b.npy', scroll(n=(128, 160, 160))[0])
    one = dict(tile=80, slab=64, workers=2, log=None, hand=1)
    s = Scroll(str(tmp_path / 'a.npy'), (0, 0, 0), a.shape, c, str(tmp_path / 'w'), **one)
    s.run()
    assert share(s) < 0.9
    s = Scroll(
        str(tmp_path / 'a.npy'),
        (0, 0, 0),
        a.shape,
        c,
        str(tmp_path / 'v'),
        second=(str(tmp_path / 'b.npy'), '0'),
        **one,
    )
    s.run()
    o = np.concatenate([s.load('patches', k)['other'] for k in range(2)])
    assert 0.02 < o.mean() < 0.5
    assert all(s.load('layers', k)['optimal'] for k in range(2)) and share(s) > 0.98


def test_a_false_contact_does_not_turn_a_bundle_inside_out():
    n = 40  # two bundles whose normals both point at the reader's right; the axis lies between them
    i = np.r_[np.arange(n - 1), n - 1]
    j = i + 1  # the last contact of the first bundle leads into the second
    i, j = np.r_[i, np.arange(n, 2 * n - 1)], np.r_[j, np.arange(n + 1, 2 * n)]
    r, c, w = np.r_[i, j], np.r_[j, i], np.ones(2 * len(i))
    o = np.argsort(r, kind='stable')
    ptr = np.r_[0, np.cumsum(np.bincount(r, minlength=2 * n))]
    radial = np.r_[np.full(n, 0.9), np.full(n, -0.9)]
    radial[[5, 50]] = 0.1, 0.1  # unclear by themselves: they follow their neighbours
    s = graph._orient(2 * n, ptr, c[o].astype(np.int64), w[o], np.arange(2 * n), radial)
    assert (s[:n] == 1).all() and (s[n:] == -1).all()
