import sys, os, json, resource, time
CODE = os.environ.get('CODE', '/home/user/vesuviusmesh')
sys.path.insert(0, CODE)
from foliation import io
from foliation.scroll import Scroll
S = '/tmp/claude-0/s/754604028403/scratchpad'
A = S + '/r2/A'
me = json.load(open(S + '/tallnew/region.json'))
gb = lambda who=resource.RUSAGE_SELF: resource.getrusage(who).ru_maxrss * 1024 / 1e9


def scroll(w, n, workers=3):
    return Scroll(me['path'], me['origin'], [n * 256] + me['shape'][1:], io.load_umbilicus(CODE + '/bench/PHerc0139_axis_9um.json'), w, me['level'], hand=me['hand'], workers=workers, log=lambda m: print(m, '%.2f GB' % gb(), flush=True))


def link(src, dst):
    os.path.lexists(dst) or os.symlink(os.path.realpath(src), dst)


def setup(w, n, reuse):
    """work dir of n slabs; patches and relations of slabs below `reuse` linked from test 1"""
    os.makedirs(w, exist_ok=True)
    for k in range(reuse):
        link(f'{S}/tallnew/patches{k:03d}.npz', f'{w}/patches{k:03d}.npz')
    for k in range(min(reuse, 18)):  # slab 18 of test 1 is the top of its region: its relations hold only there
        link(f'{S}/tallnew/relations{k:03d}.npz', f'{w}/relations{k:03d}.npz')
    if n == 19 and reuse == 19:
        link(f'{S}/tallnew/relations018.npz', f'{w}/relations018.npz')
