"""Regression checks for the experiment driver and scoring code."""

import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bench'))
import winding


def test_segment_weights_follow_coverage():
    def row(n, x):
        return dict(points=n, exact=x, within_one=x)

    scores = winding.aggregate_segments({
        'a': dict(solver=row(10, 1), fit=row(2, 1)),
        'b': dict(solver=row(10, 0), fit=row(8, 0)),
    })
    assert scores['solver']['exact'] == 0.5
    assert scores['fit']['exact'] == 0.2


def test_patch_source_validation(tmp_path):
    pytest.importorskip('resource')
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'dev'))
    from run import link_patches

    src = tmp_path / 'src'
    src.mkdir()
    s = SimpleNamespace(n=2, file=tmp_path.joinpath)
    s.file('region.json').write_text(json.dumps(dict(path='a')))
    meta = src / 'region.json'
    meta.write_text(json.dumps(dict(path='b')))
    with pytest.raises(ValueError):
        link_patches(s, src)
    meta.write_text(json.dumps(dict(path='a')))
    (src / 'patches000.npz').touch()
    with pytest.raises(FileNotFoundError):
        link_patches(s, src)
    assert not s.file('patches000.npz').is_symlink()
    (src / 'patches001.npz').touch()
    link_patches(s, src)
    link_patches(s, src)
    assert s.file('patches001.npz').samefile(src / 'patches001.npz')
