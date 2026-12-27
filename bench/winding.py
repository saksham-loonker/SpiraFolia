"""Does every wrap get the right number, over a tall piece of a scroll? Compared with what the scroll team published.

    python bench/bench.py traces ROOT                               once, for PHerc0139
    foliation-scroll ... --work WORK --out OUT                      the commands are in the README
    python bench/winding.py PHerc0139 ROOT WORK [--out OUT]
    python bench/winding.py PHercParis4 ROOT WORK [--out OUT]       downloads the references (2.6 GB) to ROOT first

PHerc0139: the hand traces w023 to w059, one full turn each. Every trace is unwrapped by its angle around the axis once for its
whole height; consecutive names are one wrap apart. w041 to w046 are left out, because there the traced surfaces contradict their
names (w042 lies on w041 and w046 on w045 for most of a turn, and w047 is two wraps beyond w046). That leaves two groups,
w023 to w040 and w047 to w059, and each group gets ONE offset for all heights and wraps together.
PHercParis4: three references. (A) the whole-scroll spiral fit (generation 19, windings 10 to 135), with one offset for everything.
(B) the hand-placed points 'same wrap' and 'n wraps apart', which need no offset. (C) the 25 hand-made segments in the public
bucket, of which 21 reach this region, with one offset per segment. The fit is judged by B and C in the same way as the solver.
Points count if they lie within 3 voxels of the prediction's surface. Points where the reference puts two different windings
within 5 voxels of each other contradict themselves and are dropped. The solver's output plays no part in these choices."""

import argparse
import glob
import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import tifffile
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import breadth_first_order, connected_components, minimum_spanning_tree
from scipy.sparse.linalg import cg
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from foliation import io, render  # noqa: E402
from foliation.scroll import Joint, Scroll  # noqa: E402

DATA = 'https://vesuvius-challenge-open-data.s3.amazonaws.com/PHercParis4/'
FIT = 'segments/20260926044226-spiral-output-generation-19/mesh/'
POINTS = 'representations/spiral/20260411134726-spiral-dataset-20261019084150/'
wrap = lambda a: (a + 0.5) % 1 - 0.5


def unwrapped(t, c):
    """Continuous winding of points with angle t (turns), unwrapped along the columns c of their surface."""
    n = c.max() + 1
    q = np.bincount(c, np.cos(2 * np.pi * t), n) + 1j * np.bincount(c, np.sin(2 * np.pi * t), n)
    s = np.bincount(c, minlength=n) > 0
    a = np.full(n, np.nan)
    a[s] = np.unwrap(np.angle(q[s])) / (2 * np.pi)
    return a[c] + wrap(t - a[c])


def traces(root, s):
    """Points of the hand traces in the region (every half node, about 10 voxels), winding by name, group."""

    def one(p):
        l = int(re.search(r'__w(\d+)_', p)[1])
        A = np.stack([tifffile.imread(f'{p}/{a}.tif') for a in 'zyx'], -1).astype(np.float64)
        v = (A > 0).all(-1)
        q = v[:-1, :-1] & v[1:, :-1] & v[:-1, 1:] & v[1:, 1:]
        P, C = [], []
        for a in (0.0, 0.5):
            for b in (0.0, 0.5):
                B = (
                    A[:-1, :-1] * (1 - a) * (1 - b)
                    + A[1:, :-1] * a * (1 - b)
                    + A[:-1, 1:] * (1 - a) * b
                    + A[1:, 1:] * a * b
                    - s.origin
                )
                k = q & (B[..., 0] >= 0) & (B[..., 0] < s.shape[0])
                P.append(B[k].astype(np.float32))
                C.append(np.nonzero(k)[1])
        P, C = np.concatenate(P), np.concatenate(C)
        return l, P, unwrapped(s.axis.turn(P).astype(np.float64), C)

    ps = [
        p
        for p in sorted(glob.glob(f'{root}/traces/PHerc0139/*'))
        if (m := re.search(r'__w(\d+)_', p)) and not 41 <= int(m[1]) <= 46
    ]
    with ThreadPoolExecutor(4) as ex:
        R = {r[0]: r[1:] for r in ex.map(one, ps)}
    rng = np.random.default_rng(0)
    off = {}
    turn = 2 * np.pi * 1200
    for a in sorted(R):
        if a - 1 not in R:
            off[a] = 0
            continue
        P, U = R[a]
        Q, W = R[a - 1]
        i = rng.choice(len(P), min(len(P), 40000), replace=False)
        j = rng.choice(len(Q), min(len(Q), 150000), replace=False)
        tree = cKDTree(
            np.c_[Q[j, 0], W[j] * turn]
        )  # which whole number of turns brings the two to the same height and angle?
        n = {
            k: np.isfinite(tree.query(np.c_[P[i, 0], (U[i] + k) * turn], distance_upper_bound=25, workers=4)[0]).sum()
            for k in range(-4, 5)
        }
        off[a] = off[a - 1] + max(n, key=n.get) + 1
    ls = sorted(R)
    return (
        np.concatenate([R[l][0] for l in ls]),
        np.concatenate([R[l][1] + off[l] for l in ls]),
        np.concatenate([np.full(len(R[l][0]), l) for l in ls]),
    )


HAND = """20230702185753 20230929220926 20231005123336 20231007101619 20231012184424 20231016151002 20231022170901 20231031143852 20231106155351
20231210121321 20231221180251 20260602204401-5753_-7 20260602225659-5753_0 20260602230115-20230702185753_v14 20260603005223-5753_-1
20260603024952-5753_-2 20260603042357-5753_-3 20260603145540-5753_-4 20260603185441-5753_-6 20260603190005-5753_-5 20260603193311-5753_-1_copy
20260603222816-20231005123336_v2_flatboi 20260604223808-20231210121321_v8 20260623141135-w046-052_jordi 20260623141649-w053-058_jordi""".split()


def fetch(root):
    out = os.path.join(root, 'paris4')
    os.makedirs(out, exist_ok=True)
    names = {
        **{n + '.tif': FIT + f'intermediate/tifxyz_normalized/{n}.tif' for n in 'xyz'},
        'windings.tif': FIT + 'spiral-fit/windings.tif',
        **{n + '.json': POINTS + n + '.json' for n in ('same_windings', 'relative_windings', 'umbilicus')},
        **{
            f'{h}/{n}.tif': f'segments/{h}/mesh/{h[:14]}-on-20260411134726-2.4um.tifxyz/{n}.tif'
            for h in HAND
            for n in 'xyz'
        },
    }

    def get(n):
        f = os.path.join(out, n)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        if not os.path.exists(f):
            urllib.request.urlretrieve(DATA + names[n], f + '.part')
            os.replace(f + '.part', f)

    with ThreadPoolExecutor(4) as ex:
        list(ex.map(get, names))
    return out


def fit(folder, s):
    Z, Y, X, W = (tifffile.imread(os.path.join(folder, n + '.tif')) for n in ('z', 'y', 'x', 'windings'))
    r, c = np.nonzero((Z > s.origin[0]) & (Z < s.origin[0] + s.shape[0]) & (W != -1))
    P = np.stack([Z[r, c], Y[r, c], X[r, c]], 1).astype(np.float64) - s.origin
    return P, unwrapped(s.axis.turn(P), c), W[r, c].astype(int)


def nearest(P, V, s):
    """The fit as a second 'solver': winding of its nearest point within 20 voxels."""
    tree = cKDTree(P)

    def at(Q, *_):
        d, j = tree.query(Q, distance_upper_bound=20, workers=4)
        ok = np.isfinite(d)
        j = np.where(ok, j, 0)
        return V[j] + wrap(s.axis.turn(Q) - V[j]), None, ok

    return at


def walk(t, ok):
    """Winding over a grid of angles, from neighbour to neighbour, for the largest connected part of the grid."""
    n = ok.sum()
    I = np.full(ok.shape, -1)
    I[ok] = np.arange(n)
    u, r = ok[:-1] & ok[1:], ok[:, :-1] & ok[:, 1:]
    a, b = np.r_[I[:-1][u], I[:, :-1][r]], np.r_[I[1:][u], I[:, 1:][r]]
    G = coo_matrix((np.ones(2 * len(a), np.int8), (np.r_[a, b], np.r_[b, a])), (n, n)).tocsr()
    c = connected_components(G, directed=False)[1]
    o, p = breadth_first_order(G, np.nonzero(c == np.bincount(c).argmax())[0][0], directed=False)
    V = np.full(n, np.nan)
    V[o[0]] = t[o[0]]
    for i, q, d in zip(o[1:], p[o[1:]], wrap(t[o[1:]] - t[p[o[1:]]])):
        V[i] = V[q] + d
    return V


def segments(folder, s, solved, fitted):
    """Hand-made segments, every second node, one offset per segment: share of points with the right winding."""
    out = {}
    for h in HAND:
        A = np.stack([tifffile.imread(os.path.join(folder, h, n + '.tif'))[::2, ::2] for n in 'zyx'], -1).astype(
            np.float64
        )
        ok = (A > 0).all(-1)
        A = A / 4 - s.origin
        ok &= ((A >= 0) & (A < s.shape)).all(-1)
        if ok.sum() < 500:
            continue
        Q = A[ok]
        V = walk(s.axis.turn(Q), ok)
        Q, V = Q[np.isfinite(V)], V[np.isfinite(V)]
        W, _, near = solved(Q)
        F, _, had = fitted(Q)
        g = np.zeros(len(Q), int)
        out[h] = dict(
            winds=round(float(np.ptp(V)), 2), solver=score(W, V, g, near, g), fit=score(F, V, g, near & had, g)
        )
    return aggregate_segments(out)


def aggregate_segments(out):
    """Weight each result by its own coverage, excluding segments without observations."""
    result = {}
    for method in ('solver', 'fit'):
        rows = [v[method] for v in out.values() if v[method]['points']]
        total = sum(v['points'] for v in rows)
        result[method] = {
            k: sum(v['points'] * v[k] for v in rows) / total if total else None
            for k in ('exact', 'within_one')
        }
    return dict(points=sum(v['solver']['points'] for v in out.values()), **result, each=out)


class Solved:
    """Winding of any point near the prediction's surface, from the work directory."""

    def __init__(s, scroll, x=None):
        s.s, s.x_of, s.k = scroll, x, None

    def slab(s, k):
        if k != s.k:
            p, l = s.s.load('patches', k), s.s.load('layers', k)
            s.C, s.N, s.x, s.sheet, s.turn = (
                p['C'],
                p['N'],
                (s.x_of[k] if s.x_of else l['x']).astype(int),
                l['sheet'],
                s.s.load('relations', k)['turn'].astype(np.float64),
            )
            s.tree = cKDTree(s.C)
            s.k = k

    def __call__(s, P, reach=9.0, off=3.0):
        W, S, ok = np.zeros(len(P)), np.zeros(len(P), int), np.zeros(len(P), bool)
        at = (P[:, 0] // s.s.slab).astype(int)
        for k in np.unique(at):
            s.slab(k)
            m = np.nonzero(at == k)[0]
            Q = P[m]
            d, i = s.tree.query(Q, k=4, distance_upper_bound=reach, workers=4)
            i = np.minimum(i, len(s.C) - 1)
            h = np.abs(np.einsum('abc,abc->ab', Q[:, None] - s.C[i], s.N[i]))
            h[~np.isfinite(d)] = 99
            b = h.argmin(1)
            q = np.arange(len(m))
            i = i[q, b]
            W[m] = s.x[i] + s.turn[i] + wrap(s.s.axis.turn(Q) - s.turn[i])
            S[m] = s.sheet[i]
            ok[m] = h[q, b] < off
        return W, S, ok


def contradicting(P, V, group, slab):
    """Points within 5 voxels of a point of the same group that has another winding."""
    bad = np.zeros(len(P), bool)
    at = (P[:, 0] // slab).astype(int) * 2 + group
    for k in np.unique(at):
        m = np.nonzero(at == k)[0]
        q = cKDTree(P[m]).query_pairs(5, output_type='ndarray')
        bad[m[q[np.abs(V[m[q[:, 0]]] - V[m[q[:, 1]]]) > 0.5].ravel()]] = True
    return bad


def score(W, V, group, ok, at, sheet=None):
    """Share of points with the right winding, one offset per group of wraps."""
    e = np.rint(W - V).astype(int)[ok]
    g = group[ok]
    for q in np.unique(g):
        u, c = np.unique(e[g == q], return_counts=True)
        e[g == q] -= u[c.argmax()]
    r = dict(
        points=int(ok.sum()),
        exact=float(np.mean(e == 0)),
        within_one=float(np.mean(abs(e) <= 1)),
        exact_by_slab=[round(float(np.mean(e[at[ok] == k] == 0)), 3) for k in np.unique(at)],
    )
    if sheet is not None:
        b = sheet[ok]
        u, n = np.unique(b, return_counts=True)
        big = b == u[n.argmax()]
        r.update(
            largest_sheet=float(big.mean()),
            largest_sheet_right=float(np.unique(e[big], return_counts=True)[1].max() / big.sum()),
        )
    return r


def hand_points(folder, s, solved):
    """Steps between successive hand-placed points of one collection: does the winding change by as much as the annotator says?"""
    out = {}
    for name in ('relative_windings', 'same_windings'):
        right = steps = off = 0
        for c in json.load(open(os.path.join(folder, name + '.json')))['collections'].values():
            p = [c['points'][k] for k in sorted(c['points'], key=int)]
            if len(p) < 2:
                continue
            Q = np.array([q['p'][::-1] for q in p], float) - s.origin
            w = np.array([q['wind_a'] or 0.0 for q in p], float)
            k = (Q[:, 0] >= 0) & (Q[:, 0] < s.shape[0])
            if k.sum() < 2:
                continue
            W, _, ok = solved(Q[k], 12.0, 4.0)
            off += int((~ok).sum())
            t = s.axis.turn(Q[k])[ok]
            e = np.rint(np.diff(W[ok]) - wrap(np.diff(t)) - (np.diff(w[k][ok]) if name[0] == 'r' else 0))
            right += int((e == 0).sum())
            steps += len(e)
        out[name] = dict(right=right / max(steps, 1), steps=steps, points_without_surface=off)
    return out


def alternatives(s, b=0.05):
    """Two simpler ways to number the same groups of patches from the same relations: name, winding of every patch by slab."""
    J = Joint(range(s.n), lambda k: s.load('relations', k), lambda k: s.load('patches', k))
    by_slab = lambda x: {k: x[J.at[k] + J.group[k]] for k in range(s.n)}
    n = J.n
    i, j, d, _, w = J.cont
    si, sj, sd, _, sw = J.stack
    i, j, si, sj = (v.astype(np.int64) for v in (i, j, si, sj))
    d, sd, w, sw = (v.astype(float) for v in (d, sd, w, sw))
    # follow the strongest contacts: a maximum spanning forest of the touching patches
    o = np.lexsort((-w, j, i))
    o = o[np.r_[True, (np.diff(i[o]) != 0) | (np.diff(j[o]) != 0)]]
    key = i[o] * n + j[o]
    F = minimum_spanning_tree(coo_matrix((1 / (w[o] + 1e-6), (i[o], j[o])), (n, n)).tocsr()).tocoo()
    e = o[np.searchsorted(key, F.row.astype(np.int64) * n + F.col)]
    a, c, q = i[e], j[e], d[e]
    G = coo_matrix((np.r_[q, -q] + 100, (np.r_[a, c], np.r_[c, a])), (n, n)).tocsr()
    piece = connected_components(G, directed=False)[1]
    size = np.bincount(piece, J.cnt)
    big = size.argmax()
    x = np.zeros(n)
    order, parent = breadth_first_order(G, np.nonzero(piece == big)[0][0], directed=False)
    step = np.asarray(G[parent[order[1:]], order[1:]]).ravel() - 100
    for u, v, q in zip(order[1:], parent[order[1:]], step):
        x[u] = x[v] + q
    print('the largest group of touching patches holds %.1f%% of the surface' % (100 * size[big] / size.sum()))
    yield 'strongest contacts', by_slab(np.rint(x))
    # the same wishes as springs: least squares over real numbers, then rounding
    i, j, d, w = np.r_[i, si], np.r_[j, sj], np.r_[d, sd], np.r_[w, b * sw]
    A = coo_matrix((np.r_[w, w], (np.r_[i, j], np.r_[j, i])), (n, n)).tocsr()
    g = np.asarray(A.sum(1)).ravel() + 1e-9
    x = cg(diags(g) - A, np.bincount(j, w * d, n) - np.bincount(i, w * d, n), rtol=1e-6, maxiter=3000, M=diags(1 / g))[
        0
    ]
    yield 'least squares, rounded', by_slab(np.rint(x))


def surfaces(out, P, V, group, s):
    """The same test on the written tifxyz files: is there a surface within 3 voxels, and does it carry the right number?"""
    G = [io.read_tifxyz(d) for d in sorted(glob.glob(out + '/w*'))]
    i = np.random.default_rng(0).choice(len(P), min(len(P), 1000000), replace=False)
    P, V, group = P[i], V[i], group[i]
    t = s.axis.turn(P)
    at = (P[:, 0] // s.slab).astype(int)
    W, ok = np.zeros(len(P)), np.zeros(len(P), bool)
    for k in np.unique(at):
        lo, hi = s.origin[0] + s.slab * k - 4, s.origin[0] + s.slab * (k + 1) + 4
        Q, n = [], []
        for g, m in G:
            r = np.nonzero(((g[..., 0] >= lo) & (g[..., 0] <= hi)).any(1))[0]
            if not len(r) or len(g) < 2:
                continue
            fine = max(int(round(1 / m['scale'][0] / 2.5)), 1)
            X, there = render.upsample(g[max(r[0] - 1, 0) : r[-1] + 2], fine)
            there &= (X[..., 0] >= lo) & (X[..., 0] <= hi)
            Q.append((X[there] - s.origin).astype(np.float32))
            n.append(np.full(len(Q[-1]), m['foliation']['turn'], np.int16))
        Q, n = np.concatenate(Q), np.concatenate(n)
        m = np.nonzero(at == k)[0]
        d, j = cKDTree(Q, balanced_tree=False, compact_nodes=False).query(P[m], distance_upper_bound=3, workers=4)
        ok[m] = np.isfinite(d)
        j = np.minimum(j, len(Q) - 1)
        q = s.axis.turn(Q[j])
        W[m] = n[j] + q + wrap(t[m] - q)
    return dict(surface_within_3=float(ok.mean()), **score(W, V, group, ok, at))


def main():
    p = argparse.ArgumentParser(description='Score a foliation-scroll work directory.')
    p.add_argument('scroll', choices=('PHerc0139', 'PHercParis4'))
    p.add_argument('root')
    p.add_argument('work')
    p.add_argument('--out', help='also score the written surfaces')
    p.add_argument('--alternatives', action='store_true', help='also score two simpler ways to use the same relations')
    a = p.parse_args()
    me = json.load(open(os.path.join(a.work, 'region.json')))
    paris = a.scroll == 'PHercParis4'
    folder = fetch(a.root) if paris else None
    axis = io.load_umbilicus(
        os.path.join(folder, 'umbilicus.json') if paris else os.path.join(HERE, 'PHerc0139_axis_9um.json')
    )
    s = Scroll(
        me['path'],
        me['origin'],
        me['shape'],
        axis,
        a.work,
        me['level'],
        slab=me['slab'],
        second=me.get('second'),
        log=None,
    )
    P, V, L = fit(folder, s) if paris else traces(a.root, s)
    k = (P[:, 1:] >= 0).all(1) & (P[:, 1:] < s.shape[1:]).all(1)
    P, V, L = P[k], V[k], L[k]
    group = np.zeros(len(L), int) if paris else (L > 43).astype(int)
    good = ~contradicting(P, V, group, s.slab)
    print('%d reference points, %.1f%% contradict each other' % (len(P), 100 - 100 * good.mean()))
    solved = Solved(s)
    W, sheet, near = solved(P)
    r = dict(
        near_prediction=float(near.mean()), **score(W, V, group, near & good, (P[:, 0] // s.slab).astype(int), sheet)
    )
    print(json.dumps(r))
    if paris:
        fitted = nearest(P, V, s)
        L0 = np.rint(L / 5).astype(int) * 5
        r['near_prediction_by_wrap'] = {int(w): round(float(near[L0 == w].mean()), 2) for w in np.unique(L0[L0 >= 10])}
        print('share of the fit within 3 voxels of the prediction, by wrap', r['near_prediction_by_wrap'])
        r['hand_points'] = dict(solver=hand_points(folder, s, solved), fit=hand_points(folder, s, fitted))
        print(json.dumps(r['hand_points']))
        r['hand_segments'] = segments(folder, s, solved, fitted)
        for h, v in r['hand_segments']['each'].items():
            print(
                '%-42s %5.2f winds  solver %.3f %.3f  fit %.3f %.3f'
                % (h, v['winds'], *(v[w][k] for w in ('solver', 'fit') for k in ('exact', 'within_one')))
            )
        print({k: v for k, v in r['hand_segments'].items() if k != 'each'})
    if a.out:
        r['surfaces'] = surfaces(a.out, P[good], V[good], group[good], s)
        print(json.dumps(r['surfaces']))
    if a.alternatives:
        for name, x in alternatives(s):
            W, _, near = Solved(s, x)(P)
            r[name] = score(W, V, group, near & good, (P[:, 0] // s.slab).astype(int))
            print(name, json.dumps(r[name]))
    json.dump(r, open(os.path.join(a.work, 'score.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
