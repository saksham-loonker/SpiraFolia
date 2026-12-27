"""bench/surfaces.py: the turn numbers of other programs' surfaces, read back at points of known winding."""

import os
import sys
import numpy as np
import pytest
from foliation import io

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'bench'))
surfaces = pytest.importorskip('surfaces')


class Axis:
    hand = 1

    @staticmethod
    def turn(P):
        return (np.arctan2(P[:, 1] - 200, P[:, 2] - 200) / (2 * np.pi)) % 1


class Scroll:
    origin, shape, axis = np.zeros(3), np.array([64, 400, 400]), Axis()


def spiral(W, z, r0=40.0, pitch=12.0, off=0.0):
    """Points of a spiral at winding W and height z, `off` voxels further out."""
    a = 2 * np.pi * W
    r = r0 + pitch * W + off
    return np.stack([z + 0 * W, 200 + r * np.sin(a), 200 + r * np.cos(a)], -1)


def turn(folder, n, cut, tool):
    W = np.linspace(n + cut + 0.002, n + cut + 0.998, 400)
    g = np.stack([spiral(W, z) for z in np.arange(4, 60, 2.0)])  # rows along z, columns along the papyrus
    meta = dict(turn=n) if tool == 'turncount' else dict(foliation=dict(turn=n)) if tool == 'foliation' else {}
    io.write_tifxyz(os.path.join(folder, f'w{n:03d}' if tool == 'sheetwalk' else f'x_w{n:03d}'), g, 2.0, 'w', meta)


@pytest.mark.parametrize('tool', ['turncount', 'sheetwalk', 'foliation'])
def test_numbers_of_other_programs_are_read_back(tmp_path, tool):
    cut = surfaces.CUT[tool]
    for n in (2, 3, 4):
        turn(str(tmp_path), n, cut, tool)
    W = np.random.default_rng(0).uniform(2.1 + cut, 4.9 + cut, 300)
    z = np.random.default_rng(1).uniform(10, 50, 300)
    P = spiral(W, z)
    got, _, near = surfaces.Surfaces(Scroll(), tool, str(tmp_path))(P)
    assert near.all()
    assert np.abs(got - W).max() < 0.01
    _, _, near = surfaces.Surfaces(Scroll(), tool, str(tmp_path))(spiral(W, z, off=6.0))  # half a pitch out
    assert not near.any()


def test_turns_of_pherc139_unrolled_are_read_with_their_own_winding(tmp_path):
    """Its locate.py: winding = turn + 1 - ((atan2(dy, dx) / 2 pi - 1/4) mod 1); PHerc0139 winds with hand -1."""

    class Minus(Axis):
        hand = -1

        @staticmethod
        def turn(P):
            return -np.arctan2(P[:, 1] - 200, P[:, 2] - 200) / (2 * np.pi)

    class S(Scroll):
        axis = Minus()

    def theirs(P, n):
        a = np.arctan2(P[..., 1] - 200, P[..., 2] - 200)
        return n + 1 - (a / (2 * np.pi) - 0.25) % 1

    def ours(W, z):  # a spiral that grows outward with hand -1: angle -2 pi W
        a = -2 * np.pi * W
        r = 40.0 + 12.0 * W
        return np.stack([z + 0 * W, 200 + r * np.sin(a), 200 + r * np.cos(a)], -1)

    keep = {2: (0.0, 0.3), 3: (0.7, 1.0), 4: (0.0, 1.0)}  # parts of turns, so that a wrong cut shows
    pts = []
    for n, (lo, hi) in keep.items():
        W = np.linspace(n - 1.2, n + 1.2, 4000)
        g = ours(W, 0.0)
        w = theirs(g, n)
        assert np.ptp(w - W) < 1e-6 or np.ptp(np.mod(w - W, 1)) < 1e-6  # their winding is ours plus a constant
        k = (w > n + lo) & (w <= n + hi)
        runs = np.split(np.nonzero(k)[0], np.nonzero(np.diff(np.nonzero(k)[0]) > 1)[0] + 1)
        run = min(runs, key=lambda r: abs(W[r].mean() - n - (lo + hi) / 2))  # one arc, chosen alike for every n
        W = W[run][1:-1]
        grid = np.stack([ours(W, z) for z in np.arange(4, 60, 2.0)])
        io.write_tifxyz(os.path.join(str(tmp_path), f'PHerc0139_t{n:03d}'), grid, 2.0, 'w', dict(turn=n))
        pts.append(np.random.default_rng(n).uniform(W[5], W[-5], 100))
    W = np.concatenate(pts)
    z = np.random.default_rng(1).uniform(10, 50, len(W))
    P = ours(W, z)
    got, _, near = surfaces.Surfaces(S(), 'voluta', str(tmp_path))(P)
    assert near.all()
    d = got - W
    assert np.ptp(d) < 0.01 and abs(d[0] - np.rint(d[0])) < 0.01  # their numbers, up to one offset for all
