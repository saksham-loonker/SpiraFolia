"""Geometry checks on synthetic scrolls whose right answer is known."""

import numpy as np
import pytest
from foliation import field, io, mesh, pipeline


def spiral(n=128, pitch=12.0, r0=150.0, thick=3.0, hole=None, touch=None):
    """Concentric wraps seen far from the axis. Returns the mask and the true wrap number of every voxel."""
    z, y, x = np.mgrid[:n, :n, :n].astype(np.float32)
    r = np.hypot(y + r0, x - n / 2) + 2 * np.sin(z / 25)
    w = np.rint(r / pitch)
    d = np.abs(r - w * pitch)
    a = d < thick / 2
    if hole:
        a &= ~((np.abs(z - n / 2) < hole) & (np.abs(x - n / 2) < hole) & (w == np.median(w)))
    if touch:
        a |= (
            (np.abs(z - n / 2) < touch)
            & (np.abs(x - n / 2) < touch)
            & (np.abs(r - (np.median(w) + 0.5) * pitch) < pitch / 2)
        )
    return (a * 255).astype(np.uint8), w.astype(int), r


def run(a, **k):
    def read(lo, hi):
        o = np.zeros(np.asarray(hi) - lo, np.uint8)
        p, q = np.clip(lo, 0, a.shape), np.clip(hi, 0, a.shape)
        o[tuple(slice(s - l, e - l) for s, e, l in zip(p, q, lo))] = a[tuple(slice(s, e) for s, e in zip(p, q))]
        return o

    return pipeline.sheets(read, a.shape, tile=k.pop('tile', 128), log=None, **k)


def wraps(m, r, pitch=12.0):
    """Wrap number(s) every sheet covers, judged from the analytic radius, and the residual distance to that wrap."""
    v = np.rint(m.V).astype(int).clip(0, np.array(r.shape) - 1)
    q = r[tuple(v.T)] / pitch
    i = np.rint(q).astype(int)
    return i, np.abs(q - i) * pitch


@pytest.mark.parametrize('kw', [dict(), dict(hole=12), dict(touch=8)], ids=['clean', 'hole', 'merger'])
def test_one_sheet_per_wrap(kw):
    a, w, r = spiral(**kw)
    m = run(a)
    assert m.optimal
    i, d = wraps(m, r)
    big = [k for k in range(len(m.area)) if m.area[k] > 6000]
    owner = [np.bincount(i[m.comp == k]).argmax() for k in big]
    assert len(set(owner)) == len(owner)  # no wrap is split
    for k in big:
        assert (i[m.comp == k] == np.bincount(i[m.comp == k]).argmax()).mean() > 0.995  # none is merged
    b = 6
    c = (slice(b, -b),) * 3
    area = np.bincount(w[c][a[c] > 0]) / 3  # foreground clear of the volume border
    full = np.nonzero(area > 0.75 * area.max())[0]
    assert len(full) >= 9 and set(full) <= set(owner)  # outermost wraps included


def test_hole_is_filled_at_the_right_depth():
    a, w, r = spiral(hole=12)
    m = run(a)
    i, d = wraps(m, r)
    n = a.shape[0] / 2
    s = (np.abs(m.V[:, 0] - n) < 8) & (np.abs(m.V[:, 2] - n) < 8)  # 12 minus the 3-voxel support radius
    s &= i == int(np.median(w))
    assert s.sum() > 50 and np.percentile(d[s], 95) < 1.5 and not m.sup[s].any()


def test_tiles_do_not_change_the_result():
    a, w, r = spiral(touch=8)
    m1, m2 = run(a, tile=128), run(a, tile=64)
    assert len(m1.area) == len(m2.area) and np.allclose(np.sort(m1.area), np.sort(m2.area), rtol=0.03)


def test_level_sets_are_disjoint_and_manifold():
    rng = np.random.default_rng(0)
    f = field.layer_field(rng.uniform(0, 40, (400, 3)), rng.integers(0, 5, 400), (40, 40, 40))
    V, L, W, Q = field.level_sets(f, 2.0)
    assert (L[Q] == L[Q[:, :1]]).all()
    e = np.sort(np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]), 1)
    _, c = np.unique(e, axis=0, return_counts=True)
    assert (c <= 4).all() and (c > 2).mean() < 0.02


def test_flatten_is_isometric_on_a_cylinder_and_tifxyz_round_trips(tmp_path):
    u, v = np.meshgrid(np.arange(0, 300, 2.0), np.arange(0, 160, 2.0))
    V = np.stack([v, 60 * np.sin(u / 60) + 100, 60 * np.cos(u / 60) + 100], -1).reshape(-1, 3)
    i = np.arange(len(V)).reshape(u.shape)
    Q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    U, T, sg, W = mesh.flatten(V, Q)
    d = mesh.distortion(sg, W)
    assert d['iso10'] > 0.999 and d['flipped'] == 0
    g, c = mesh.to_grid(U, T, V, np.ones(len(V)), 10.0)
    io.write_tifxyz(str(tmp_path / 's'), g, 10.0, 's')
    h, meta = io.read_tifxyz(str(tmp_path / 's'))
    assert np.array_equal(g, h) and meta['scale'] == [0.1, 0.1]
    ok = g[..., 0] >= 0
    assert np.allclose(np.hypot(g[ok][:, 1] - 100, g[ok][:, 2] - 100), 60, atol=0.2)


def scroll(n=(48, 160, 160), pitch=12.0, thick=3.0, hand=1, rmin=14.0, rmax=72.0):
    """One continuous spiral around an axis inside the volume. Returns the mask and the true winding (radius / pitch)."""
    z, y, x = np.mgrid[: n[0], : n[1], : n[2]].astype(np.float32)
    dy, dx = y - n[1] / 2 + 0.3, x - n[2] / 2 + 0.2 + 3 * np.sin(z / 20)
    r = np.hypot(dy, dx)
    t = hand * np.arctan2(dy, dx) / (2 * np.pi)
    k = r / pitch - t
    return (((np.abs(k - np.rint(k)) * pitch < thick / 2) & (r > rmin) & (r < rmax)) * 255).astype(np.uint8), (
        lambda z: np.stack([z, 0 * z + n[1] / 2 - 0.3, n[2] / 2 - 0.2 - 3 * np.sin(z / 20)], -1)
    )


@pytest.mark.parametrize('hand', [1, -1])
def test_a_spiral_around_the_axis_is_one_sheet(hand):
    from foliation.graph import Axis

    a, c = scroll(hand=hand)
    ax = Axis(c, None)
    m = run(a, axis=ax)
    assert ax.hand == hand and m.optimal
    r = np.linalg.norm(ax.offset(m.V.astype(float)), axis=1) / 12
    e = m.W - r
    e -= np.median(e)
    assert (
        m.area.max() > 0.97 * m.area.sum() and np.abs(e[m.sup]).max() < 0.25
    )  # one sheet, and its winding is the true one ...
    assert (np.abs(e) > 0.25).mean() < 0.02  # ... but for a fringe bridged past the two loose ends
    assert m.W.max() - m.W.min() > 4


def test_debris_between_wraps_does_not_break_the_spiral():
    from foliation import graph, solve, surfels

    a, c = scroll(pitch=14.0)
    ax = graph.Axis(c, 1)
    p = np.stack(np.mgrid[:48, :160, :160], -1).astype(float)
    r = np.linalg.norm(ax.offset(p), axis=-1)
    t = ax.turn(p)
    k = r / 14.0 - t
    a[
        (np.abs(k - np.floor(k) - 0.5) * 14 < 1.2)
        & (np.floor(k) == 3)
        & (np.abs(t) < 0.06)
        & (np.abs(p[..., 0] - 24) < 10)
    ] = 255
    s = surfels.extract(a)
    largest = {}
    for settle in (0, 8000):
        g, q, x, sheet, keep = solve.layers(s, lambda ax: graph.build(s, axis=ax), axis=ax, settle=settle)
        n = np.bincount(sheet, s.cnt)
        largest[settle] = n.max() / n.sum()
    assert largest[8000] > 0.95 and largest[0] < 0.8  # the first pass alone does cut it
    C = s.C
    k = np.linalg.norm(ax.offset(C), axis=1) / 14.0 - ax.turn(C)
    d = (np.abs(k - 3.5) < 0.1) & (s.cnt > 20)
    assert d.any() and not keep[d].any()  # and the debris is not meshed


def test_field_and_mesh_do_not_depend_on_boxes():
    from foliation import graph

    c = lambda z: np.stack([np.asarray(z, float), 60 + 0 * np.asarray(z, float), 60 + 0 * np.asarray(z, float)], -1)
    ax = graph.Axis(c, 1)
    shape = (40, 120, 120)
    rng = np.random.default_rng(1)
    P = (rng.uniform(0, 1, (60000, 3)) * (np.array(shape) + 6) - 3).astype(
        np.float32
    )  # some just outside, as ghosts are
    r = np.linalg.norm(ax.offset(P), axis=1)
    val = r / 9
    k = (np.abs(val - ax.turn(P) - np.rint(val - ax.turn(P))) < 0.03) & (r > 12)
    P, val = P[k], (np.rint(val - ax.turn(P)) + ax.turn(P))[k]
    f = field.layer_field(P, val, shape)
    g = field.layer_field(P, val, shape, tile=48)
    assert np.abs(f - g).max() < 2e-3
    a = field.level_sets(f, 2.0, ax, visit=mesh.supporter(P, val, np.zeros(len(P), int)))
    b = field.level_sets(f, 2.0, ax, tile=32, visit=mesh.supporter(P, val, np.zeros(len(P), int)))
    assert len(a[0]) == len(b[0]) > 1000 and len(a[3]) == len(b[3])
    key = lambda V, W, *_: np.lexsort((W, *V.T))
    i, j = key(*a[:1], a[2]), key(*b[:1], b[2])
    for u, v in zip(a, b):
        if u is not a[3]:
            assert np.allclose(u[i], v[j], atol=1e-4)
    q = lambda o: np.sort(
        np.round(np.concatenate([o[0][o[3]].mean(1), o[2][o[3]].mean(1)[:, None]], 1) @ [1.0, 7.3, 53.1, 391.7], 1)
    )
    assert np.allclose(q(a), q(b), atol=0.2)


def test_long_strips_keep_their_length():
    u, v = np.meshgrid(np.arange(4000) * 16.0, np.arange(9) * 16.0)
    V = np.stack([v, 900 * np.sin(u / 900), 900 * np.cos(u / 900)], -1).reshape(-1, 3)
    i = np.arange(len(V)).reshape(u.shape)
    U, T, sg, W = mesh.flatten(V, np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), 2)
    assert abs(np.ptp(U[:, 0]) / np.ptp(u) - 1) < 2e-3 and mesh.distortion(sg, W)['iso10'] > 0.999


def test_coarsening_never_merges_two_wraps():
    """Two wraps 5 voxels apart, in cells of 8, with the same layer index (as on the two sides of the cut around an axis)."""
    u, v = np.meshgrid(np.arange(0, 80, 2.0), np.arange(0, 80, 2.0))
    n = u.size
    i = np.arange(n).reshape(u.shape)
    q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    V = np.concatenate([np.stack([v, u, 0 * u + 1], -1).reshape(-1, 3), np.stack([v, u, 0 * u + 6], -1).reshape(-1, 3)])
    W = np.r_[np.full(n, 2.5), np.full(n, 3.5)]
    X, T, s = mesh.coarsen(V, W, np.concatenate([q, q + n]), np.ones(2 * n), 8.0)
    assert set(np.round(X[:, 2], 6)) <= {1.0, 6.0}
