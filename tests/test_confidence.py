"""Confidence from the slip margin: it changes no number and gives every piece and vertex a value."""

import json
import os
import numpy as np
import tifffile
from test_scroll import tall
from foliation import confidence, io
from foliation.scroll import main


def test_confidence_changes_nothing_and_covers_every_piece(tmp_path):
    path, a, c = tall(tmp_path)
    json.dump([list(map(float, c(float(z)))) for z in range(0, 193, 8)], open(tmp_path / 'axis.json', 'w'))
    w, o = str(tmp_path / 'w'), str(tmp_path / 'o')
    main(
        [
            path,
            '--umbilicus',
            str(tmp_path / 'axis.json'),
            '--work',
            w,
            '--out',
            o,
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
    before = {f: np.load(os.path.join(w, f))['x'] for f in os.listdir(w) if f.startswith('layers')}
    xyz = {p: open(os.path.join(o, p, 'x.tif'), 'rb').read() for p in os.listdir(o) if p.startswith('w')}
    pm, sm = confidence.run(w, o, io.load_umbilicus(str(tmp_path / 'axis.json')), workers=2, log=lambda m: None)
    for f, x in before.items():
        assert (np.load(os.path.join(w, f))['x'] == x).all()
    d = json.load(open(os.path.join(o, 'turns.json')))
    assert all(p['confidence'] is not None and p['confidence'] >= 0 for p in d['pieces'])
    for p in d['pieces']:
        assert open(os.path.join(o, p['name'], 'x.tif'), 'rb').read() == xyz[p['name']]
        g = tifffile.imread(os.path.join(o, p['name'], 'x.tif'))
        cf = tifffile.imread(os.path.join(o, p['name'], 'confidence.tif'))
        assert cf.shape == g.shape and (cf[g > 0] >= 0).all() and (cf[g <= 0] == -1).all()
    z = np.load(os.path.join(o, 'confidence_parts.npz'))
    names = [str(n) for n in z['names']]
    for p in d['pieces']:  # the published confidence is the margin per ridge point of the piece
        i = names.index(p['name'])
        assert np.isclose(p['margin'], z['piece_margin'][i]) and np.isclose(
            p['confidence'], p['margin'] / max(z['piece_points'][i], 1)
        )
        part = tifffile.imread(os.path.join(o, p['name'], 'part.tif'))
        cf = tifffile.imread(os.path.join(o, p['name'], 'confidence.tif'))
        own = (part < 0) & (cf >= 0)
        assert np.allclose(cf[own], p['confidence'], rtol=1e-5)
    big = max(d['pieces'], key=lambda p: p['area_vox2'])
    assert big['confidence'] > 0  # a whole turn of a clean spiral cannot slip for free
    from foliation import pcl

    rows = pcl.crossings(o, io.load_umbilicus(str(tmp_path / 'axis.json')), -1, dz=32.0)
    assert len(rows) and np.isfinite(rows[:, 9]).all() and (rows[:, 9] >= 0).all()
    doc, _ = pcl.collections(rows, dz=32.0)
    plain, _ = pcl.collections(rows[:, :9], dz=32.0)
    pts = [p for c in doc['collections'].values() for p in c['points'].values()]
    assert pts and all('confidence' in p for p in pts)
    assert [p['wind_a'] for p in pts] == [
        p['wind_a'] for c in plain['collections'].values() for p in c['points'].values()
    ]
