"""Benchmark: do two methods connect a surface prediction the way the scroll team's hand-checked traces do?

    python bench/bench.py traces ROOT                       download the traced meshes (about 170 MB)
    python bench/bench.py window ROOT WINDOW                download prediction + CT of one window, build its ground truth
    python bench/bench.py run    ROOT WINDOW                run foliation on it and score the mesh
    python bench/bench.py sf     ROOT WINDOW PATH/sheet_decouple    run and score ScrollFiesta's untangler
    python bench/bench.py table  ROOT                       print all stored scores

Ground truth: the scroll team's traced tifxyz meshes published in the open data bucket. Identity is resolved geometrically:
  piece    = connected part of one traced mesh inside the window
  sheet    = pieces that lie on top of each other (two people traced the same wrap)
  conflict = two sheets observed stacked along the surface normal (or ordered transitively)
Only *conflicting* sheets can count as a merger, so an unknown relation is never scored as an error.
"""

import glob
import gzip
import json
import os
import re
import subprocess
import sys
import time
import numpy as np
import tifffile
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

STEP = 4.0  # GT sample spacing (voxels); one sample ~ STEP^2 voxels^2
MERGE_MIN = 100  # samples (~1600 vox^2, i.e. 40x40) of each of two stacked sheets that make a component "merged"


def reliable(P, I, UV, d, r=5, near=1.5, frac=0.9):
    """Traced samples whose surroundings hug the prediction: >= frac of the (2r+1)^2 uv-neighbourhood lies within `near` voxels.

    Uses only the trace and the shared input, never a method's output. It removes stretches where registration drift
    carries a trace across the gap to another band; a wrap cut there continues as a separate sheet."""
    keep = np.zeros(len(P), bool)
    ok = d <= near
    for i in np.unique(I):
        k = np.nonzero(I == i)[0]
        c = np.rint(UV[k] / STEP).astype(int)
        c -= c.min(0) - r - 1
        shp = tuple(c.max(0) + r + 2)
        A = np.zeros(shp)
        B = np.zeros(shp)
        A[c[:, 0], c[:, 1]] = 1
        B[c[:, 0], c[:, 1]] = ok[k]
        from scipy.ndimage import uniform_filter

        a, b = uniform_filter(A, 2 * r + 1), uniform_filter(B, 2 * r + 1)
        keep[k] = ok[k] & (b[c[:, 0], c[:, 1]] >= frac * a[c[:, 0], c[:, 1]])
    return keep


def gt_sheets(P, N, I, UV, names, reach=80.0):
    n = len(P)
    # pieces: connect uv-neighbours of the same mesh
    cell = np.rint(UV / STEP).astype(np.int64)
    key = (I.astype(np.int64) << 44) | ((cell[:, 0] + 4096) << 22) | (cell[:, 1] + 4096)
    od = np.argsort(key)
    ks = key[od]
    rows, cols = [], []
    for du, dv in ((1, 0), (0, 1), (1, 1), (1, -1), (2, 0), (0, 2)):
        k2 = key + (du << 22) + dv
        j = np.searchsorted(ks, k2)
        j[j == n] = n - 1
        hit = ks[j] == k2
        a = np.nonzero(hit)[0]
        b = od[j[hit]]
        ok = np.linalg.norm(P[a] - P[b], axis=1) < 4 * STEP
        rows.append(a[ok])
        cols.append(b[ok])
    r = np.concatenate(rows)
    c = np.concatenate(cols)
    _, piece = connected_components(coo_matrix((np.ones(len(r), np.int8), (r, c)), (n, n)), directed=False)
    cnt = np.bincount(piece)
    keep = cnt[piece] >= 200
    P, N, I, piece = P[keep], N[keep], I[keep], piece[keep]
    _, piece = np.unique(piece, return_inverse=True)
    np_ = piece.max() + 1
    # relations between pieces: walk along the normal from a subsample and note every other piece met
    t = cKDTree(P)
    sub = np.arange(0, len(P), 7)
    same = np.zeros((np_, np_))
    stack = np.zeros((np_, np_))
    for h in np.arange(-reach, reach + 1, 2.0):
        d, j = t.query(P[sub] + h * N[sub], distance_upper_bound=2.0, workers=4)
        k = np.isfinite(d)
        a_, b_ = sub[k], j[k]
        m = (piece[a_] != piece[b_]) & (np.abs(np.einsum('ij,ij->i', N[a_], N[b_])) > 0.6)
        np.add.at(same if abs(h) < 2.5 else stack, (piece[a_[m]], piece[b_[m]]), 1.0 if abs(h) >= 2.5 else 1 / 3)
    same = same + same.T
    stack = stack + stack.T
    # identical wraps traced twice; the clause "same >> stack" keeps genuinely stacked sheets apart
    u = (same > 30) & (same > 2 * stack)
    k, sheet = connected_components(coo_matrix(u), directed=False)
    S = np.zeros((k, k))
    C = np.zeros((k, k))
    np.add.at(S, (sheet[:, None].repeat(np_, 1), sheet[None].repeat(np_, 0)), stack)
    np.add.at(C, (sheet[:, None].repeat(np_, 1), sheet[None].repeat(np_, 0)), same)
    np.fill_diagonal(S, 0)
    np.fill_diagonal(C, 0)
    conf = (S > 30) & (S > 2 * C)
    w = [''] * k
    for q in range(np_):
        nm = names[I[piece == q][0]].split('__')[1]
        w[sheet[q]] = nm if not w[sheet[q]] else w[sheet[q]]
    return P, N, sheet[piece], conf, w


def evaluate(P, sheet, conf, pts, lab, tol=2.5, sel=None):
    """pts/lab: labelled surface points. sel: optional mask of GT samples to score."""
    if sel is not None:
        P, sheet = P[sel], sheet[sel]
    n = len(P)
    ns = conf.shape[0]
    t = cKDTree(pts)
    d, j = t.query(P, distance_upper_bound=tol, workers=4)
    cov = np.isfinite(d)
    _, comp = np.unique(lab, return_inverse=True)
    c = comp[j[cov]]
    s = sheet[cov]
    M = coo_matrix((np.ones(len(c)), (c, s)), (comp.max() + 1, ns)).tocsr()
    M.sum_duplicates()
    Ns = np.bincount(sheet, minlength=ns).astype(float)
    good = 0.0
    merged_area = 0.0
    nm = 0
    rec = 0.0
    prec_d = 0.0
    prec_n = 0.0
    for i in range(M.shape[0]):
        a, b = M.indptr[i], M.indptr[i + 1]
        if a == b:
            continue
        ss, v = M.indices[a:b], M.data[a:b]
        big = ss[v >= MERGE_MIN]
        bad = len(big) > 1 and conf[np.ix_(big, big)].any()
        if bad:
            nm += 1
            merged_area += v.sum()
        else:
            good += (v**2).sum()
        rec += (v**2).sum()
        cf = conf[np.ix_(ss, ss)].astype(float)
        prec_n += (v**2).sum()
        prec_d += (v**2).sum() + v @ cf @ v
    oracle = (Ns**2).sum()
    P_, R_ = prec_n / max(prec_d, 1), rec / oracle
    return dict(
        coverage=cov.mean(),
        ecsa=good / oracle,
        merged_components=nm,
        merged_area=merged_area / max(cov.sum(), 1),
        pair_precision=P_,
        pair_recall=R_,
        pair_f1=2 * P_ * R_ / max(P_ + R_, 1e-9),
        mean_correct_area_vox2=good / n * STEP**2,
        gt_area_vox2=n * STEP**2,
    )


def fmt(name, r):
    return (
        f'{name:28s} cov {r["coverage"]:.3f}  ECSA {r["ecsa"]:.3f}  mergedComps {int(r["merged_components"]):3d}  mergedArea {r["merged_area"]:.3f}'
        f'  prec {r["pair_precision"]:.3f} rec {r["pair_recall"]:.3f} F1 {r["pair_f1"]:.3f}  E[area] {r["mean_correct_area_vox2"]:.0f}'
    )


BUCKET = 'https://vesuvius-challenge-open-data.s3.amazonaws.com/'
HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, 'windows.json')))


def load_traces(root, scroll, o, step=4.0, margin=0):
    """Sample every traced mesh inside a window. Returns pts(zyx, window frame), normals, mesh id, names, grid uv index."""
    PP = []
    NN = []
    II = []
    UV = []
    names = []
    o = np.array(o, np.float32)
    for p in sorted(glob.glob(f'{root}/traces/{scroll}/*')):
        A = np.stack([tifffile.imread(f'{p}/{a}.tif').astype(np.float32) for a in 'zyx'], -1)
        m = json.load(open(p + '/meta.json'))
        st = 1 / m['scale'][0]
        v = (A > 0).all(-1)
        names.append(os.path.basename(p))
        i = len(names) - 1
        lo = o - 60
        hi = o + 512 + 60
        inn = v & ((A >= lo) & (A < hi)).all(-1)
        q = (
            v[:-1, :-1]
            & v[1:, :-1]
            & v[:-1, 1:]
            & v[1:, 1:]
            & (inn[:-1, :-1] | inn[1:, 1:] | inn[1:, :-1] | inn[:-1, 1:])
        )
        r, c = np.nonzero(q)
        if len(r) == 0:
            continue
        k = max(1, int(round(st / step)))
        f = (np.arange(k) + 0.5) / k
        a00, a10, a01, a11 = A[r, c], A[r + 1, c], A[r, c + 1], A[r + 1, c + 1]
        el = np.maximum(np.linalg.norm(a10 - a00, axis=1), np.linalg.norm(a01 - a00, axis=1))
        ok = el < 3 * st
        for fu in f:
            for fv in f:
                P = a00 * (1 - fu) * (1 - fv) + a10 * fu * (1 - fv) + a01 * (1 - fu) * fv + a11 * fu * fv
                du = (a10 - a00) * (1 - fv) + (a11 - a01) * fv
                dv = (a01 - a00) * (1 - fu) + (a11 - a10) * fu
                n = np.cross(du, dv)
                n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
                w = ok & ((P >= o + margin) & (P < o + 512 - margin)).all(1)
                PP.append(P[w] - o)
                NN.append(n[w])
                II.append(np.full(w.sum(), i))
                UV.append(np.stack([(r + fu) * st, (c + fv) * st], 1)[w])
    return np.concatenate(PP), np.concatenate(NN), np.concatenate(II), np.concatenate(UV), names


def traces(root):
    """All current tifxyz segments that the team moved into the frame of the benchmark volumes."""
    import requests
    from concurrent.futures import ThreadPoolExecutor

    s = requests.Session()
    raw = s.get(BUCKET + 'metadata.min.json', timeout=60).content
    meta = json.loads(gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw)['samples']
    jobs = []
    for k, v in CFG['volumes'].items():
        for sid, seg in meta[k]['segments'].items():
            for a in seg['data']:
                if (
                    a['type'] == 'tifxyz-transformed'
                    and a.get('parameters', {}).get('target_volume') == v['id']
                    and 'superseded_by' not in a.get('properties', {})
                ):
                    jobs.append((k, sid, seg['suffix'], a['origins'][0]['path']))

    def one(j):
        k, sid, suffix, p = j
        o = f'{root}/traces/{k}/{sid}__{suffix or "x"}'
        os.makedirs(o, exist_ok=True)
        r = s.get(BUCKET, params={'list-type': '2', 'prefix': p}, timeout=60).text
        for key in re.findall(r'<Key>([^<]+)</Key>', r):
            b = os.path.basename(key)
            if b in ('x.tif', 'y.tif', 'z.tif', 'meta.json') and not os.path.exists(o + '/' + b):
                q = s.get(BUCKET + requests.utils.quote(key), timeout=120)
                q.raise_for_status()
                open(o + '/' + b, 'wb').write(q.content)

    with ThreadPoolExecutor(16) as ex:
        list(ex.map(one, jobs))
    print(len(jobs), 'traced meshes')


def window(root, w):
    import edt
    from foliation.io import Volume

    scroll = w.rsplit('_', 1)[0]
    o = np.array(CFG['windows'][w]['origin'])
    v = CFG['volumes'][scroll]
    d = f'{root}/{w}'
    os.makedirs(d + '/cubes_PRED', exist_ok=True)
    os.makedirs(d + '/cubes_RAW', exist_ok=True)
    for kind, p in (
        (
            'PRED',
            f'{scroll}/representations/predictions/surfaces/{v["id"]}-surface-20260413222639-surface-m7-L0-th0.2.zarr',
        ),
        ('RAW', f'{scroll}/volumes/{v["id"]}-{v["scan"]}-masked.zarr'),
    ):
        a = Volume(BUCKET + p).read(o, o + 512)
        np.save(f'{d}/{kind}.npy', a)
        for z, y, x in np.ndindex(4, 4, 4):
            c = a[z * 128 : z * 128 + 128, y * 128 : y * 128 + 128, x * 128 : x * 128 + 128]
            tifffile.imwrite(
                f'{d}/cubes_{kind}/z{o[0] + 128 * z:05d}_y{o[1] + 128 * y:05d}_x{o[2] + 128 * x:05d}.tif',
                (c > 0).astype(np.uint8) if kind == 'PRED' else c,
                photometric='minisblack',
            )
    P, N, I, UV, names = load_traces(root, scroll, o)
    n0 = len(P)
    dist = edt.edt(np.load(d + '/PRED.npy') == 0, parallel=4)[tuple(np.clip(np.rint(P).astype(int), 0, 511).T)]
    k = reliable(P, I, UV, dist)
    P, N, sheet, conf, _ = gt_sheets(P[k], N[k], I[k], UV[k], names)
    np.savez(d + '/truth.npz', P=P, N=N, sheet=sheet, conf=conf)
    print(
        w,
        'traced samples',
        n0,
        'kept %.2f' % (len(P) / n0),
        'sheets',
        conf.shape[0],
        'stacked pairs',
        int(conf.sum() // 2),
    )


def _score(root, w, name, pts, lab, tol, **extra):
    z = np.load(f'{root}/{w}/truth.npz')
    r = evaluate(z['P'], z['sheet'], z['conf'], pts, lab, tol=tol)
    print(w, fmt(name, r), extra)
    json.dump(dict({k: float(v) for k, v in r.items()}, **extra), open(f'{root}/{w}/score_{name}.json', 'w'), indent=1)


def run(root, w):
    from foliation import pipeline

    a = np.load(f'{root}/{w}/PRED.npy')

    def read(lo, hi):
        o = np.zeros(np.asarray(hi) - lo, np.uint8)
        p, q = np.clip(lo, 0, a.shape), np.clip(hi, 0, a.shape)
        o[tuple(slice(s - l, e - l) for s, e, l in zip(p, q, lo))] = a[tuple(slice(s, e) for s, e in zip(p, q))]
        return o

    t = time.time()
    m = pipeline.sheets(read, a.shape, log=None)
    _score(root, w, 'foliation', m.V, m.comp, 3.0, seconds=round(time.time() - t, 1), optimal=bool(m.optimal))


def sf(root, w, exe, threads='4'):
    import cc3d

    d = f'{root}/{w}'
    t = time.time()
    subprocess.run(
        [exe, d, d + '/sf_grid', '--threads', threads], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    t = time.time() - t
    o = CFG['windows'][w]['origin']
    V = np.zeros((512,) * 3, np.uint8)
    for f in glob.glob(d + '/sf_grid/cubes_PRED/*.tif'):
        c = [int(q) - b for q, b in zip(re.findall(r'[zyx](\d+)', os.path.basename(f)), o)]
        V[c[0] : c[0] + 128, c[1] : c[1] + 128, c[2] : c[2] + 128] = tifffile.imread(f)
    cc = cc3d.connected_components(V, connectivity=26)
    _score(root, w, 'scrollfiesta', np.argwhere(V > 0), cc[V > 0], 2.5, seconds=round(t, 1))


def table(root):
    for w, c in CFG['windows'].items():
        for f in sorted(glob.glob(f'{root}/{w}/score_*.json')):
            print(f'{c["role"]:10s} {w:14s}', fmt(os.path.basename(f)[6:-5], json.load(open(f))))


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(HERE))
    commands = {'traces': traces, 'window': window, 'run': run, 'sf': sf, 'table': table}
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        print(__doc__)
        sys.exit(0 if len(sys.argv) > 1 and sys.argv[1] in ('-h', '--help') else 2)
    commands[sys.argv[1]](*sys.argv[2:])
