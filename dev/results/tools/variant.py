"""python variant.py HEIGHT BASEWORK VARIANTWORK OPT NAME : weakest-seam solve on a cached plain solve, scored with dev/run.py's scores().
OPT = 'off' only builds the cache and scores the plain solve."""
import os, sys, time, json, pickle, resource
REPO = '/home/user/vesuviusmesh'
sys.path[:0] = [REPO, REPO + '/bench', REPO + '/dev']
import run  # dev/run.py, unchanged
from foliation import io, fibres, scroll

def main():
    height, base, work, opt, name = sys.argv[1:]
    height = int(height)
    t0 = time.time()
    folder = run.winding.fetch('/home/user/data')
    origin, shape = run.BOX[height]
    os.makedirs(work, exist_ok=True)
    for f in ('patches000.npz', 'relations000.npz', 'fibres000.npz'):
        if not os.path.exists(f'{work}/{f}'):
            os.symlink(os.path.abspath(f'{base}/{f}'), f'{work}/{f}')
    s = scroll.Scroll(run.M7, origin, (256, *shape[1:]), io.load_umbilicus(f'{folder}/umbilicus.json'), work, hand=1,
                      second=(run.RECTO, '2'), threads=fibres.Fibres(run.FIBRES))
    cache = f'{base}/solve.pkl'
    plain = scroll.Joint.solve
    def solve(J, a, b, settle, log):
        if os.path.exists(cache):
            J.last, x, ok = pickle.load(open(cache, 'rb'))
        else:
            x, ok = plain(J, a, b, settle, log)
            pickle.dump((J.last, x, ok), open(cache, 'wb'), protocol=4)
        return x, ok
    scroll.Joint.solve = solve
    if opt != 'off':
        os.environ[scroll.OPTION] = opt
    for k in ('layers000.npz',):
        if os.path.exists(s.file(k)):
            os.remove(s.file(k))
    t1 = time.time()
    s.solve()
    t2 = time.time()
    r = dict(height=height, slabs=1, opt=opt, optimal=bool(s.load('layers', 0)['optimal']), **run.scores(s, folder))
    r['solve_stage_seconds'] = round(t2 - t1)
    r['seconds_this_time'] = round(time.time() - t0)
    r['peak_gb'] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 1)
    json.dump(r, open(f'/home/user/logs/{name}.json', 'w'), indent=1)
    show(name, r)

def show(name, r):
    q, e = r['on_papyrus'], r['elsewhere']
    print(name, 'papyrus %.4f %.4f %.3f | else %.4f %.4f %.3f | seg %.4f %.4f' % (q['exact'], q['within_one'], q['scored'],
          e['exact'], e['within_one'], e['scored'], *r['segments'].values()))
    print('  pairs', [round(v['right'], 4) for v in r['pairs'].values()], 'hand', {k: (round(v['right'], 4), v['steps']) for k, v in r['hand_points'].items()})
    print('  ', r.get('seconds_this_time'), 's', r.get('peak_gb'), 'GB', 'optimal', r['optimal'])

if __name__ == '__main__':
    main()
