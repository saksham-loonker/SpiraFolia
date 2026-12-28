"""Fetch the spiral-fit inputs of z [Z0,Z1) from the official S3 copy. Usage: fetch.py OUT Z0 Z1"""
import sys, os, json, urllib.request, urllib.parse, re, hashlib, collections, numpy as np
from concurrent.futures import ThreadPoolExecutor
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 's3ls.py')).read())
import urllib3
OUT, Z0, Z1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
pool = urllib3.ProxyManager(os.environ['HTTPS_PROXY'], ca_certs='/root/.ccr/ca-bundle.crt', maxsize=32,
                            retries=urllib3.Retry(8, backoff_factor=0.5, status_forcelist=[429,500,502,503,504]))
def read(name, start=None, end=None):
    h = {} if start is None else {'Range': f'bytes={start}-{end-1}'}
    r = pool.request('GET', B + D + urllib.parse.quote(name), headers=h)
    assert r.status == (200 if start is None else 206), (name, r.status)
    assert start is None or len(r.data) == end - start
    return r.data
def save(name, path=None):
    path = path or os.path.join(OUT, name)
    if os.path.exists(path): return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path + '.part', 'wb').write(read(name)); os.replace(path + '.part', path)
tp = ThreadPoolExecutor(32)
# small files
for n in ('umbilicus.json', 'abs_winding.json', 'relative_windings.json', 'same_windings.json'): save(n, f'{OUT}/points_heldout/{n}' if n != 'umbilicus.json' else f'{OUT}/{n}')
for folder in ('outer_shell/', 'winding_inference/', 'eval_fibers/'):
    k, _, _ = ls(D + folder); list(tp.map(lambda x: save(x[0][len(D):]), k)); print(folder, len(k), sum(s for _, s in k), flush=True)
# patches: meta first, then those whose bbox meets [Z0-64, Z1+64)
keys = dict(ls(D + 'verified_patches/')[0])
names = sorted({k[len(D):].split('/')[1] for k in keys})
list(tp.map(lambda p: save(f'verified_patches/{p}/meta.json', f'{OUT}/patch_meta/{p}.json'), [p for p in names if D+f'verified_patches/{p}/meta.json' in keys]))
chosen = []
for p in names:
    f = f'{OUT}/patch_meta/{p}.json'
    if not os.path.exists(f): continue
    bb = json.load(open(f)).get('bbox')
    if bb is None or (bb[1][2] >= Z0 - 64 and bb[0][2] < Z1 + 64): chosen.append(p)
files = [(k[len(D):], s) for k, s in keys.items() if k[len(D):].split('/')[1] in set(chosen)]
print('patches', len(names), 'chosen', len(chosen), 'bytes', sum(s for _, s in files), flush=True)
assert sum(s for _, s in files) < 2.5e9
list(tp.map(lambda x: save(x[0]), files))
# lasagna normals: only the bricks of the z range, written as a smaller resident pool
src = 'lasagna_inputs/las_008_nx.ome.zarr.respool_g4_pair/'
for n in ('meta.json', 'table.npy', 'brick_coords.npy'): save(src + n, f'{OUT}/pool_index/{n}')
meta = json.load(open(f'{OUT}/pool_index/meta.json')); places = np.load(f'{OUT}/pool_index/brick_coords.npy'); table = np.load(f'{OUT}/pool_index/table.npy')
lo, hi = (Z0 // 4) // 32, -(-(-(-Z1 // 4)) // 32)
rows = np.flatnonzero((places[:, 0] >= lo - 1) & (places[:, 0] <= hi))   # one brick of margin below and above
assert (np.diff(rows) == 1).all(), 'bricks not contiguous'
dst = f'{OUT}/cache/lasagna/s1slab/normals_g4'; os.makedirs(dst, exist_ok=True)
t = np.zeros_like(table); t[tuple(places[rows].T)] = np.arange(1, len(rows) + 1)
np.save(f'{dst}/table.npy', t)
np.save(f'{dst}/brick_coords.npy', np.concatenate([np.full((1, 3), -1, places.dtype), places[rows]]))
size = 32 ** 3
for c in range(2):
    f = f'{dst}/channel_{c}.u8'
    if os.path.exists(f) and os.path.getsize(f) == size * (len(rows) + 1): continue
    with open(f, 'wb') as out:
        out.write(bytes(size))
        chunks = [(a, min(a + 256, rows[-1] + 1)) for a in range(rows[0], rows[-1] + 1, 256)]
        for data in ThreadPoolExecutor(8).map(lambda ab: read(f'{src}channel_{c}.u8', ab[0] * size, ab[1] * size), chunks):
            out.write(data)
m = dict(meta, rows=len(rows) + 1)
json.dump(m, open(f'{dst}/meta.json', 'w'), indent=1)
print('normals bricks', len(rows), 'of', len(places), 'bytes', 2 * size * (len(rows) + 1), flush=True)
