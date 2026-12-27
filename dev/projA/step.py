"""step.py extract K | relate K N WORKDIR | strip K : one heavy step for one slab of the 30-slab region (frozen code)."""
from common import *
import numpy as np
import zipfile


def savez(path, **d):  # an npz that np.load reads as usual, compressed at level 1 to save disk
    with zipfile.ZipFile(path + '.part', 'w', zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for n, v in d.items():
            with z.open(n + '.npy', 'w', force_zip64=True) as f:
                np.lib.format.write_array(f, np.asanyarray(v))
    os.replace(path + '.part', path)


if __name__ == '__main__':
    op, k = sys.argv[1], int(sys.argv[2])
    t = time.time()
    if op == 'extract':
        s = scroll(A + '/s30', 30, workers=4)
        if s.missing('patches').count(k):
            s.missing = lambda kind: [k]
            s.save = lambda name, **d: savez(s.file(name), **d)
            s.extract()
    elif op == 'relate':
        n, w = int(sys.argv[3]), sys.argv[4]
        s = scroll(w, n)
        if k in s.missing('relations'):
            savez(s.file(f'relations{k:03d}.npz'), **s.relate(k))
    else:  # keep only what the joint solve reads (C, cnt), to save disk
        f = f'{A}/s30/patches{k:03d}.npz'
        if not os.path.islink(f):
            p = np.load(f)
            if 'N' in p.files:
                savez(f, C=p['C'], cnt=p['cnt'], key=p['key'])
    print(f'RESULT {" ".join(sys.argv[1:4])} s={time.time() - t:.1f} peak_GB={gb():.3f} worker_peak_GB={gb(resource.RUSAGE_CHILDREN):.3f}', flush=True)
