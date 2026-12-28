"""bench/spiralfit.py: winding meshes written in the fitter's export layout are read back as one continuous sheet."""

import json
import os
import sys

import numpy as np
import pytest
import tifffile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'bench'))
spiralfit = pytest.importorskip('spiralfit')

R0, DR, C = 100.0, 30.0, 500.0


def write(folder, w, top_to_bottom):
    """One winding of an Archimedean spiral, stored the way save_tifxyz stores it: columns reversed."""
    theta = np.linspace(0, 1, 90, endpoint=False)
    z = np.arange(0, 200, 20.0)
    r = R0 + DR * (w + theta)
    g = np.stack(
        np.broadcast_arrays(z[:, None], C + r * np.sin(2 * np.pi * theta), C + r * np.cos(2 * np.pi * theta)), -1
    )
    g = g[:: -1 if top_to_bottom is False else 1, ::-1].astype(np.float32)
    os.makedirs(folder)
    for k, name in enumerate('zyx'):
        tifffile.imwrite(os.path.join(folder, name + '.tif'), g[..., k])
    with open(os.path.join(folder, 'meta.json'), 'w') as f:
        json.dump(dict(grid_orientation=dict(z_direction_is_top_to_bottom=top_to_bottom), scale=[0.05, 0.05]), f)


@pytest.mark.parametrize('top_to_bottom', [True, False, None])
def test_windings_read_back_with_their_steps(tmp_path, top_to_bottom):
    refs, mesh = tmp_path / 'refs', tmp_path / 'mesh'
    refs.mkdir()
    (refs / 'umbilicus.json').write_text(
        json.dumps(dict(control_points=[dict(x=C, y=C, z=0), dict(x=C, y=C, z=200)]))
    )
    for w in (3, 4, 5, 10):
        write(mesh / f'w{w:03d}_tag', w, top_to_bottom)
    write(mesh / 'w004_spliced_tag', 40, top_to_bottom)  # must be ignored
    s = spiralfit.region(str(refs), 0, 200)
    P, V, W = spiralfit.load_fit(str(mesh), s)
    assert sorted(set(W)) == [3, 4, 5, 10]
    turns = s.axis.turn(P)
    radius = np.hypot(P[:, 1] - C, P[:, 2] - C)
    want = (radius - R0) / DR  # the continuous winding of an Archimedean spiral
    off = V[W < 10] - want[W < 10]
    assert np.ptp(off) < 1e-3 and abs(off[0] - round(off[0])) < 1e-3
    assert np.allclose((V - turns) - np.round(V - turns), 0, atol=1e-3)
    at = spiralfit.winding.nearest(P, V, s)
    Q = np.array([[100.0, C, C + R0 + DR * w] for w in (3, 4, 5)])
    got, _, ok = at(Q)
    assert ok.all() and np.allclose(np.diff(got), 1, atol=1e-3)


def test_points_on_a_patch_are_found(tmp_path):
    """A flat patch with a hole: points on it, or within 3 voxels, are near; points over the hole or far off are not."""
    g = np.zeros((80, 80, 3), np.float32)
    g[..., 0] = 100
    g[..., 1], g[..., 2] = np.meshgrid(20.0 * np.arange(80) + 50, 20.0 * np.arange(80) + 50, indexing='ij')
    g[10, 10] = -1
    os.makedirs(tmp_path / 'p')
    for k, name in enumerate('zyx'):
        tifffile.imwrite(tmp_path / 'p' / (name + '.tif'), g[..., k])
    (tmp_path / 'p' / 'meta.json').write_text(json.dumps(dict(scale=[0.05, 0.05])))
    s = spiralfit.SimpleNamespace(origin=np.array([0, 0, 0]))
    Q = np.array([[100, 90, 90], [102, 1000, 1000], [110, 1000, 1000], [100, 250, 250], [100, 1590, 90]], float)
    assert spiralfit.near_patches(str(tmp_path), s, Q).tolist() == [True, True, False, False, True]
