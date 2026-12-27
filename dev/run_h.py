"""Method H at one development height: python dev/run_h.py HEIGHT WORK PATCHES NAME [slabs]; H_MODE, H_E as in foliation/density.py."""
import json, os, resource, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run
from run import *
from foliation.density import Density
LAS = P + 'lasagna/20260411134726-lasagna-20260419180421-L2/PHercParis4-20260411134726-las-sd2-5b17ff6c.lasagna.json'
if __name__ == '__main__':
    z, work, patches, name = int(sys.argv[1]), *sys.argv[2:5]
    n = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    root = os.environ.get('ROOT_REF', 'data'); folder = f'{root}/paris4'; t0 = time.time()
    o, sh = BOX[z]
    s = Scroll(M7, o, (256 * n, *sh[1:]), io.load_umbilicus(f'{folder}/umbilicus.json'), work, hand=1, second=(RECTO, '2'), threads=fibres.Fibres(FIBRES), dense=None if os.environ.get('H_MODE') == 'off' else Density(LAS))
    for k in range(n):
        for kind in ('patches', 'relations', 'fibres'):
            f, g = s.file(f'{kind}{k:03d}.npz'), os.path.abspath(f'{patches}/{kind}{k:03d}.npz')
            if not os.path.exists(f) and os.path.exists(g) and (kind == 'patches' or os.path.exists(f'{patches}/density')):
                os.symlink(g, f)
    s.relations(); s.follow()
    if s.dense: open(s.file('density'), 'w').close()
    s.solve()
    r = dict(height=z, slabs=n, mode=os.environ.get('H_MODE'), e=os.environ.get('H_E'), optimal=bool(s.load('layers', 0)['optimal']), **scores(s, folder), seconds=round(time.time() - t0), gb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 1))
    os.makedirs('dev/results', exist_ok=True); json.dump(r, open(f'dev/results/{name}.json', 'w'), indent=1)
    print(name, 'on %.4f %.4f (%.3f) | off %.4f %.4f | all %.4f %.4f |' % (*[r['on_papyrus'][k] for k in ('exact', 'within_one', 'scored')], *[r['elsewhere'][k] for k in ('exact', 'within_one')], *r['segments'].values()), ' '.join('%.4f' % v['right'] for v in r['pairs'].values()), '| points', [round(v['right'], 3) for v in r['hand_points'].values()], r['seconds'], 's', r['gb'], 'GB', flush=True)
