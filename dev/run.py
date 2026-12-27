"""One development height of Scroll 1, from the public predictions to scores.

    python dev/run.py HEIGHT WORK [--slabs 1|3] [--first] [--patches DIR] [--no-second] [--no-fibres] [--root ROOT] [--name NAME]

HEIGHT is 8320 or 9984; other heights are not for development. WORK keeps every stage, an interrupted run goes on there. --slabs 1 is
the first 256 slices. --patches DIR links the patches of an earlier run of the same height, slabs and inputs instead of extracting
them again (about 8 minutes per slab). ROOT keeps the references (2.6 GB, downloaded once). Scores: bench/winding.py's
hand-made segments and hand-placed points, and bench/papyrus.py; both files stay as they are. Writes dev/results/NAME.json."""

import argparse
import json
import os
import resource
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'bench')]
import numpy as np  # noqa: E402
import papyrus  # noqa: E402
import winding  # noqa: E402
from foliation import fibres, io  # noqa: E402
from foliation.scroll import Scroll  # noqa: E402

P = winding.DATA + 'representations/predictions/'
M7 = (
    P + 'surfaces/20260411134726-surface-20260413222639-surface-m7-L2-th0.2.zarr'
)  # level 0: 9.6 um, the voxels used throughout
RECTO = P + 'surfaces/20260411134726-surface-20260413141734-surface-recto-2um-ps256-L0-th0.45.zarr'  # level 0: 2.4 um
FIBRES = P + 'fibers/20260411134726-fibers-20260915212757-L1/PHercParis4-20260411134726-las-sd1-7ff0ce6c.lasagna.json'
BOX = {8320: ((8320, 1216, 1792), (768, 4928, 5760)), 9984: ((9984, 1216, 1792), (768, 5248, 5888))}


def scores(s, folder):
    solved = winding.Solved(s)
    t = papyrus.tiles(folder, s)
    on = t['contrast'][t['tile']] > papyrus.CLEAR
    W, _, near = solved(t['P'])
    r = dict(**papyrus.shares(t, on, W, near), pairs=papyrus.pairs(t, on, W, near))
    r['hand_points'] = winding.hand_points(folder, s, solved)
    r['segments'] = winding.segments(folder, s, solved, solved)['solver']
    return r


def link_patches(s, source):
    """Validate all inputs before linking any cached slab."""
    with open(os.path.join(source, 'region.json')) as f:
        previous = json.load(f)
    with open(s.file('region.json')) as f:
        current = json.load(f)
    for region in (previous, current):
        region.pop('hand', None)  # winding is assigned after extraction
    if previous != current:
        raise ValueError('Patch source has different inputs or region bounds')
    links = []
    for k in range(s.n):
        name = f'patches{k:03d}.npz'
        src, dst = os.path.abspath(os.path.join(source, name)), s.file(name)
        if not os.path.isfile(src):
            raise FileNotFoundError(src)
        if os.path.lexists(dst):
            if not os.path.samefile(src, dst):
                raise ValueError(f'Conflicting cached patches: {dst}')
        else:
            links.append((src, dst))
    for src, dst in links:
        os.symlink(src, dst)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('height', type=int, choices=BOX)
    p.add_argument('work')
    p.add_argument('--slabs', type=int, default=1, choices=(1, 3))
    p.add_argument('--first', action='store_true', help='stop after the patches')
    p.add_argument('--patches')
    p.add_argument('--no-second', action='store_true')
    p.add_argument('--no-fibres', action='store_true')
    p.add_argument('--root', default='data')
    p.add_argument('--name')
    p.add_argument('--workers', type=int, default=3)
    a = p.parse_args()
    t0 = time.time()
    folder = winding.fetch(a.root)
    origin, shape = BOX[a.height]
    shape = (256 * a.slabs, *shape[1:])
    s = Scroll(
        M7,
        origin,
        shape,
        io.load_umbilicus(f'{folder}/umbilicus.json'),
        a.work,
        hand=1,
        second=None if a.no_second else (RECTO, '2'),
        threads=None if a.no_fibres else fibres.Fibres(FIBRES),
        workers=a.workers,
    )
    if a.patches:
        link_patches(s, a.patches)
    s.extract()
    if a.first:
        return
    s.relations()
    if s.threads:
        s.follow()
    s.solve()
    r = dict(height=a.height, slabs=a.slabs, optimal=bool(s.load('layers', 0)['optimal']), **scores(s, folder))
    r['seconds_this_time'] = round(time.time() - t0)
    r['peak_gb'] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1e9 if sys.platform == 'darwin' else 1e6), 1)
    os.makedirs(f'{HERE}/results', exist_ok=True)
    with open(f'{HERE}/results/{a.name or os.path.basename(os.path.abspath(a.work))}.json', 'w') as f:
        json.dump(r, f, indent=1)
    q = r['on_papyrus']
    print('on papyrus: exact %.4f, within one %.4f, scored %.3f' % (q['exact'], q['within_one'], q['scored']))
    q = r['elsewhere']
    print('elsewhere:  exact %.4f, within one %.4f, scored %.3f' % (q['exact'], q['within_one'], q['scored']))
    print('all segments, as in winding.py: exact %.4f, within one %.4f' % tuple(r['segments'].values()))
    print('pairs right:', {k: round(v['right'], 4) for k, v in r['pairs'].items()})
    print('hand points:', {k: (round(v['right'], 4), v['steps']) for k, v in r['hand_points'].items()})
    print('%d s, %.1f GB' % (r['seconds_this_time'], r['peak_gb']))


if __name__ == '__main__':
    main()
