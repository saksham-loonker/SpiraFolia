"""Fibres: tracing, assignment to patches, and what they add to the solve, on a synthetic spiral."""

import json
import numpy as np
import zarr
from scipy.ndimage import gaussian_filter
from test_geometry import scroll
from test_scroll import make
from foliation import fibres
from foliation.scroll import main

PITCH = 12


def threads(folder, c, n, heights, r0=20, r1=70, hand=1):
    """Fibres along the wraps of `scroll` at the given heights, as a published prediction at half the resolution."""
    P, V = np.zeros(tuple(v // 2 for v in n), np.float32), np.zeros((2,) + tuple(v // 2 for v in n), np.float32)
    for z in heights:
        t = np.arange(r0 / PITCH, r1 / PITCH, 0.0005)  # r = pitch * winding
        a = 2 * np.pi * t * hand
        o = c(np.full(len(t), float(z)))[:, 1:]
        p = np.c_[np.full(len(t), z), o[:, 0] + PITCH * t * np.sin(a), o[:, 1] + PITCH * t * np.cos(a)]
        i = np.floor(p / 2).astype(int)
        ok = ((i >= 0) & (i < P.shape)).all(1)
        i, a = tuple(i[ok].T), a[ok]
        P[i] = 1
        V[0][i], V[1][i] = -np.sin(a), np.cos(a)
    w = gaussian_filter(P, 0.7) + 1e-6
    V = np.stack([gaussian_filter(v * P, 0.7) / w for v in V])
    V /= np.maximum(np.linalg.norm(V, axis=0), 1e-6)
    folder.mkdir()
    for name, a in (
        ('presence', np.clip(w / w.max() * 400, 0, 255)),
        ('nx', V[0] * 127.5 + 127.5),
        ('ny', V[1] * 127.5 + 127.5),
    ):
        zarr.open_group(str(folder / f'{name}.zarr'), 'w').create_dataset(
            '3', data=a.astype(np.uint8), chunks=(32,) * 3
        )
    f = folder / 'x.lasagna.json'
    f.write_text(json.dumps(dict(groups={k: dict(zarr=f'{k}.zarr/3') for k in ('presence', 'nx', 'ny')})))
    return str(f)


def torn(n, hand=1):
    """Two wraps are missing all around, so the prediction does not say how many there are."""
    a, c = scroll(n=n, hand=hand)
    g = np.stack(np.meshgrid(*map(np.arange, n), indexing='ij'), -1)[..., 1:]
    r = np.linalg.norm(g - c(np.arange(float(n[0])))[:, None, None, 1:], axis=-1)
    a[(r > 30) & (r < 57)] = 0
    return a, c


def share(s):
    """Patches with the right winding, one offset for all slabs."""
    e = []
    for k in range(s.n):
        p, l, q = s.load('patches', k), s.load('layers', k), s.load('relations', k)
        t = np.linalg.norm(s.axis.offset(p['C'].astype(float)), axis=1) / PITCH
        e.append(np.rint(l['x'] + q['turn'] - t)[l['use'] & (p['cnt'] > 30)])
    e = np.concatenate(e)
    return np.unique(e, return_counts=True)[1].max() / len(e)


def test_a_fibre_is_followed_through_a_gap_and_past_a_crossing_one():
    P, X, Y = (np.full((24, 24, 120), v, np.uint8) for v in (0, 127, 127))
    P[12, 12, 5:115], X[12, 12, 5:115] = 255, 255
    P[12, 12, 60:63] = 0
    P[4:21, 12, 30], X[4:21, 12, 30] = 200, 127  # crosses it at a right angle
    p, f = fibres.trace(P, X, Y)
    n = np.bincount(f)
    q = p[f == n.argmax()]
    assert np.ptp(q[:, 2]) > 105 and np.abs(q[:, :2] - 12).max() < 0.5


def test_fibres_count_the_wraps_across_a_tear(tmp_path):
    n = (128, 160, 160)
    a, c = torn(n)
    np.save(tmp_path / 'a.npy', a)
    path = str(tmp_path / 'a.npy')
    f = threads(tmp_path / 'f', c, n, (17, 45, 81, 109))
    s = make(path, a, c, tmp_path / 'w', hand=1)
    s.run()
    assert share(s) < 0.9
    s.threads = fibres.Fibres(f)
    s.follow()
    r = s.load('fibres', 0)
    assert len(r['C']) > 20 and r['count'].sum() > 200
    s.solve()  # notices that there is new evidence
    assert all(s.load('layers', k)['optimal'] for k in range(2)) and share(s) > 0.98


def test_a_fibre_prediction_of_another_scan(tmp_path):
    n = (64, 160, 160)
    a, c = torn(n)
    f = threads(tmp_path / 'f', c, n, (17, 45))
    A = fibres.Fibres(f)
    M = np.c_[[[0, 0, 2.0], [0, 2.0, 0], [2.0, 0, 0]], [0, 0, 0]]  # its z axis is our x axis
    v = [zarr.open(p, 'r')[k][:] for p, k in A.at]
    for (p, k), w in zip(A.at, v):
        zarr.open_group(p, 'w').create_dataset(k, data=w.transpose(2, 1, 0), chunks=(32,) * 3)
    B, lo = fibres.Fibres(f, M).read((0, 0, 0), n)
    assert (lo == 0).all() and np.array_equal(B[0].transpose(2, 1, 0), v[0])


def test_command_line_with_fibres(tmp_path):
    n = (64, 160, 160)
    a, c = torn(n)
    np.save(tmp_path / 'a.npy', a)
    json.dump([list(map(float, c(float(z)))) for z in range(0, 65, 8)], open(tmp_path / 'axis.json', 'w'))
    f = threads(tmp_path / 'f', c, n, (17, 45))
    main([str(tmp_path / 'a.npy'), '--umbilicus', str(tmp_path / 'axis.json'), '--work', str(tmp_path / 'w'), '--out', str(tmp_path / 'o'),
          '--workers', '2', '--step', '8', '--min-area', '1500', '--fill', '30', '--fibres', f])  # fmt: skip
    assert json.load(open(tmp_path / 'o' / 'turns.json'))['optimal']
