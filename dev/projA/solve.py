"""CODE=dir solve.py WORKDIR NSLABS : the joint solve alone (patches and relations present)."""
from common import *

if __name__ == '__main__':
    w, n = sys.argv[1], int(sys.argv[2])
    s = scroll(w, n)
    assert not s.missing('patches') and not s.missing('relations')
    t = time.time()
    s.solve()
    print(f'RESULT code={CODE} slabs={n} solve_s={time.time() - t:.1f} peak_GB={gb():.3f}', flush=True)
