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
