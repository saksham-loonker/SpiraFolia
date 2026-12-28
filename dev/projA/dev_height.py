"""CODE=dir dev_height.py rel|solve Z : Scroll 1 development height with fibres, patches and fibre pieces of the frozen 0.5.0 run."""
import os, sys, shutil, resource, time
sys.path.insert(0, os.environ.get('CODE', '/home/user/vesuviusmesh'))
S = '/tmp/claude-0/s/754604028403/scratchpad'
sys.path.insert(0, S + '/work')
from foliation import io, fibres
from foliation.scroll import Scroll
from full import M, F, BOX

if __name__ == '__main__':
    op, z = sys.argv[1], int(sys.argv[2])
    w, ref = f'{S}/r2/A/d{z}', f'{S}/p4/off{z}'
    os.makedirs(w, exist_ok=True)
    os.path.exists(f'{w}/region.json') or shutil.copy(f'{ref}/region.json', w)
    for n in ('patches', 'fibres'):
        for k in range(3):
            os.path.lexists(f'{w}/{n}{k:03d}.npz') or os.symlink(f'{ref}/{n}{k:03d}.npz', f'{w}/{n}{k:03d}.npz')
    gb = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 / 1e9
    s = Scroll(M, *BOX[z], io.load_umbilicus(S + '/p4/meta/umbilicus.json'), w, threads=fibres.Fibres(F), workers=3, log=lambda m: print(m, '%.2f GB' % gb(), flush=True))
    t = time.time()
    s.relations() if op == 'rel' else s.solve()
    print(f'RESULT {op} z{z} s={time.time() - t:.1f} peak_GB={gb():.3f}', flush=True)
