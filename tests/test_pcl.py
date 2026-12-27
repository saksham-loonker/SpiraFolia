"""foliation-pcl on surfaces of a known spiral: every ray steps out one winding per sheet, gaps and wrong steps are cut."""

import json
import numpy as np
from foliation import io, pcl


def spiral(folder, turns, split=(), hand=1, centre=(500.0, 500.0)):
    """Surfaces of the spiral r = 50 + 20 * winding, winding = turn + angle, angle in [-1/2, 1/2), as foliation writes them."""
    z = np.arange(8.0, 201.0, 8.0)
    for n in turns:
        t = np.linspace(-0.5, 0.5, 400, endpoint=False) + 1 / 800
        parts = [t[t < 0], t[t >= 0]] if n in split else [t]
        for r, tt in enumerate(parts):
            rad = 50 + 20 * (n + tt + 0.5)
            a = hand * 2 * np.pi * tt
            g = np.stack(np.broadcast_arrays(z[:, None], centre[0] + rad * np.sin(a), centre[1] + rad * np.cos(a)), -1)
            io.write_tifxyz(
                f'{folder}/w{n:03d}_{r}', g.astype(np.float64), 20.0, f'w{n:03d}_{r}', dict(foliation=dict(turn=n))
            )
    with open(f'{folder}/axis.json', 'w') as f:
        json.dump([[0, *centre], [400, *centre]], f)


def run(folder, hand=1, **k):
    rows = pcl.crossings(folder, io.load_umbilicus(f'{folder}/axis.json'), hand)
    return pcl.collections(rows, **k)


def test_every_ray_steps_one_winding_per_sheet(tmp_path):
    spiral(tmp_path, range(10), split=(3,))
    rel, counts = run(tmp_path)
    assert rel['vc_pointcollections_json_version'] == '1'
    assert counts['split_at_wrong_steps'] == 0 and counts['split_at_gaps'] == 0 and counts['outward'] == 1
    assert counts['collections'] == 4 * 32  # heights 0, 64, 128, 192 that the surfaces reach, 32 rays
    ids = [k for c in rel['collections'].values() for k in c['points']]
    assert len(ids) == len(set(ids))  # point IDs unique in the document, as vc_object_ingest requires
    for c in rel['collections'].values():
        p = [c['points'][k] for k in sorted(c['points'], key=int)]
        w = np.array([q['wind_a'] for q in p])
        assert len(p) == 10 and (np.diff(w) == 1).all()
        assert c['metadata'] == {'winding_is_absolute': False}
        P = np.array([q['p'] for q in p])  # x y z
        r = np.hypot(P[:, 0] - 500, P[:, 1] - 500)
        assert (np.diff(r) > 0).all()


def test_gaps_and_the_other_hand(tmp_path):
    spiral(tmp_path, [0, 1, 2, 4, 5, 6], hand=-1)
    rel, counts = run(tmp_path, hand=-1)
    assert counts['split_at_gaps'] == 4 * 32 and counts['split_at_wrong_steps'] == 0
    assert all((np.diff([q['wind_a'] for q in c['points'].values()]) == 1).all() for c in rel['collections'].values())
    rel, counts = run(tmp_path, hand=-1, max_step=2)
    assert counts['split_at_gaps'] == 0 and counts['collections'] == 4 * 32


def test_a_wrong_sheet_is_cut_out(tmp_path):
    spiral(tmp_path, range(6))
    meta = json.load(open(f'{tmp_path}/w002_0/meta.json'))
    meta['foliation']['turn'] = 9  # the third sheet numbered wrongly
    json.dump(meta, open(f'{tmp_path}/w002_0/meta.json', 'w'))
    rel, counts = run(tmp_path)
    assert counts['split_at_wrong_steps'] == 4 * 32
    for c in rel['collections'].values():
        w = np.array([c['points'][k]['wind_a'] for k in sorted(c['points'], key=int)])
        assert (np.diff(w) == 1).all()
