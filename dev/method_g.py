"""Method G, agreement: solve one region with different inputs and see where the numbers agree.

    python dev/method_g.py recto HEIGHT WORK [--root ROOT]            recto as the first prediction, m7 where it has nothing
    python dev/method_g.py disturbed HEIGHT BASE [--runs 5]           BASE solved again with every weight times exp(0.7 n)
    python dev/method_g.py agree HEIGHT BASE NAME=WORK ... [--runs 5] agreement, uncertainty marks and the majority vote

BASE is a finished work directory of dev/run.py, NAME=WORK other finished runs of the same region. Everything here runs only
when this file is called: the solver itself is unchanged. Same regions and scoring functions as dev/run.py and bench/.
The references are used for scoring only: offsets between runs and the uncertainty marks come from BASE's own patch centres."""

import argparse
import json
import os
import resource
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'bench')]
import numpy as np  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402
import run  # noqa: E402
import papyrus  # noqa: E402
import winding  # noqa: E402
from foliation import fibres, io  # noqa: E402
from foliation.scroll import Joint, Scroll  # noqa: E402

SIGMA, BLOCK = 0.7, 512


def region(a, work, path=run.M7, level='0', second=(run.RECTO, '2')):
    folder = winding.fetch(a.root)
    origin, shape = run.BOX[a.height]
    s = Scroll(
        path,
        origin,
        (256 * a.slabs, *shape[1:]),
        io.load_umbilicus(f'{folder}/umbilicus.json'),
        work,
        level,
        hand=1,
        second=second,
        threads=fibres.Fibres(run.FIBRES),
        workers=3,
    )
    return folder, s


def opened(a, work):
    """A finished work directory, whatever its inputs were, for reading only."""
    folder = winding.fetch(a.root)
    with open(f'{work}/region.json') as f:
        m = json.load(f)
    assert m['origin'] == list(run.BOX[a.height][0]) and m['shape'][0] == 256 * a.slabs, m
    axis = io.load_umbilicus(f'{folder}/umbilicus.json')
    s = Scroll(
        m['path'],
        m['origin'],
        m['shape'],
        axis,
        work,
        m['level'],
        hand=m.get('hand', 1),
        second=m.get('second'),
        log=None,
    )
    return folder, s


def peak():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 1)


def scored(s, folder, solved):
    """dev/run.py's scores for any `solved`."""
    t = papyrus.tiles(folder, s)
    on = t['contrast'][t['tile']] > papyrus.CLEAR
    W, _, near = solved(t['P'])
    r = dict(**papyrus.shares(t, on, W, near), pairs=papyrus.pairs(t, on, W, near))
    r['hand_points'] = winding.hand_points(folder, s, solved)
    r['segments'] = winding.segments(folder, s, solved, solved)['solver']
    return r


def show(r):
    for name in ('on_papyrus', 'elsewhere'):
        q = r[name]
        print(f'{name}: exact {q["exact"]:.4f}, within one {q["within_one"]:.4f}, scored {q["scored"]:.3f}')
    print('all segments, as in winding.py: exact %.4f, within one %.4f' % tuple(r['segments'].values()))
    print('pairs right:', {k: round(v['right'], 4) for k, v in r['pairs'].items()})
    print('hand points:', {k: (round(v['right'], 4), v['steps']) for k, v in r['hand_points'].items()}, flush=True)


def write(name, r):
    os.makedirs(f'{HERE}/results', exist_ok=True)
    with open(f'{HERE}/results/{name}.json', 'w') as f:
        json.dump(r, f, indent=1)


def recto(a):
    t0 = time.time()
    folder, s = region(a, a.work[0], run.RECTO, '2', (run.M7, '0'))
    s.extract()
    s.relations()
    s.follow()
    s.solve()
    r = dict(height=a.height, slabs=a.slabs, optimal=bool(s.load('layers', 0)['optimal']), **run.scores(s, folder))
    r.update(seconds_this_time=round(time.time() - t0), peak_gb=peak())
    write(os.path.basename(os.path.abspath(a.work[0])), r)
    show(r)
    print('%d s, %.1f GB' % (r['seconds_this_time'], r['peak_gb']))


def disturbed(a):
    """Every weight of the joint problem times exp(SIGMA n), n standard normal; solved as Scroll.solve does."""
    _, s = opened(a, a.work[0])
    J = Joint(
        range(s.n),
        lambda k: s.load('relations', k),
        lambda k: s.load('patches', k),
        threads=lambda k: s.load('fibres', k),
    )
    w, sw = J.cont[4], J.stack[4]
    for i in range(a.runs + 1):
        f = s.file(f'disturbed{i}.npz')
        if os.path.exists(f):
            continue
        t0 = time.time()
        if i:  # run 0 is undisturbed and must give the baseline again
            r = np.random.default_rng(i)
            J.cont = (*J.cont[:4], w * np.exp(SIGMA * r.standard_normal(len(w))).astype(np.float32))
            J.stack = (*J.stack[:4], sw * np.exp(SIGMA * r.standard_normal(len(sw))).astype(np.float32))
        x, ok = J.solve(1.0, 0.05, 8000, None)
        np.savez(f, **{str(k): x[J.at[k] + J.group[k]] for k in range(s.n)}, optimal=ok, seconds=time.time() - t0)
        print(f'run {i}: optimal {ok}, {time.time() - t0:.0f} s, peak {peak()} GB', flush=True)
        if i == 0:
            for k in range(s.n):
                d = x[J.at[k] + J.group[k]] - s.load('layers', k)['x']
                print(f'run 0 against layers, slab {k}: {len(np.unique(d))} different offset(s)', flush=True)


def mode(v):
    u, c = np.unique(v, return_counts=True)
    return u[c.argmax()] if len(u) else 0


class Voters:
    """BASE and other runs. steps(P) says how many wraps each other run is away from BASE at P, after its offset."""

    def __init__(s, base, others, block=None):
        s.base, s.others, s.block = base, others, block
        C = []
        for k in range(base.s.n):
            use = base.s.load('layers', k)['use']
            C.append(base.s.load('patches', k)['C'][use])
        s.C = np.concatenate(C).astype(np.float64)
        W, _, near = base(np.clip(s.C, [0, -np.inf, -np.inf], [base.s.shape[0] - 1e-3, np.inf, np.inf]))
        s.offset, s.where = [], []
        for o in others:
            Wo, _, no = o(np.clip(s.C, [0, -np.inf, -np.inf], [base.s.shape[0] - 1e-3, np.inf, np.inf]))
            k = near & no
            d = np.rint(Wo[k] - W[k]).astype(int)
            s.offset.append(mode(d))
            if block:
                q = (s.C[k] // block).astype(int)
                key = q[:, 0] * 1000000 + q[:, 1] * 1000 + q[:, 2]
                order = np.argsort(key, kind='stable')
                u, start = np.unique(key[order], return_index=True)
                s.where.append((u, np.array([mode(v) for v in np.split(d[order], start[1:])])))

    def steps(s, P, reach=9.0, off=3.0):
        P = np.array(P, float)
        P[:, 0] = np.clip(P[:, 0], 0, s.base.s.shape[0] - 1e-3)  # centres of patches a little outside the region
        W, S, near = s.base(P, reach, off)
        D, has = np.zeros((len(s.others), len(P)), int), np.zeros((len(s.others), len(P)), bool)
        for i, o in enumerate(s.others):
            Wo, _, no = o(P, reach, off)
            offset = np.full(len(P), s.offset[i])
            if s.block:
                q = (P // s.block).astype(int)
                key = q[:, 0] * 1000000 + q[:, 1] * 1000 + q[:, 2]
                u, v = s.where[i]
                j = np.minimum(np.searchsorted(u, key), len(u) - 1)
                offset = np.where(u[j] == key, v[j], offset)
            D[i], has[i] = np.rint(Wo - W).astype(int) - offset, no
        return W, S, near, D, has

    def __call__(s, P, reach=9.0, off=3.0):
        """BASE moved to the number most runs give; on a tie BASE stays. Where BASE has no surface, none is added."""
        W, S, near, D, has = s.steps(P, reach, off)
        best, count = np.zeros(len(P), int), 1 + ((D == 0) & has).sum(0)
        for i in range(len(D)):
            n = ((D == D[i]) & has).sum(0)  # BASE counts only for 0
            n += D[i] == 0
            k = has[i] & (n > count)
            best[k], count[k] = D[i][k], n[k]
        return W + best, S, near


def pair_points(t, on, W, near, n=4000000):
    """The very pairs of papyrus.pairs (same draws, same seed), as indices into the tile points, and which are right."""
    k = on & np.isfinite(t['v'])
    P, h, v = t['P'][k], t['h'][k], t['v'][k]
    e = np.where(near, np.rint(W - np.nan_to_num(t['v'])), np.nan)[k]
    r = np.random.default_rng(0)
    tree, A, B = cKDTree(np.c_[P, h * 1e5]), [], []
    for d in (40, 150, 400):
        i = r.choice(len(P), min(60000, len(P)), False)
        g, j = tree.query(
            np.c_[P[i] + r.normal(size=(len(i), 3)) * d / 1.7, h[i] * 1e5], distance_upper_bound=30, workers=-1
        )
        A.append(i[np.isfinite(g)])
        B.append(j[np.isfinite(g)])
    c, o = np.bincount(h), np.argsort(h, kind='stable')
    i = r.integers(len(P), size=n)
    A.append(i)
    B.append(o[((np.cumsum(c) - c)[h[i]] + r.random(n) * c[h[i]]).astype(int)])
    A, B = np.concatenate(A), np.concatenate(B)
    d, dv = np.linalg.norm(P[A] - P[B], axis=1), np.abs(v[A] - v[B])
    both = np.isfinite(e[A]) & np.isfinite(e[B])
    index, out = np.nonzero(k)[0], {}
    for name, (a, b, lo, hi) in papyrus.KINDS.items():
        g = both & (d > a) & (d < b) & (dv >= lo) & (dv < hi)
        out[name] = (index[A[g]], index[B[g]], e[A[g]] == e[B[g]])
    return out


def curve(score, right):
    """Area under the curve (does a higher score mean right more often?) and accuracy against the share kept."""
    u, inv = np.unique(score, return_inverse=True)
    pos, all_ = np.bincount(inv, right, len(u)), np.bincount(inv, minlength=len(u)).astype(float)
    neg = all_ - pos
    below = np.cumsum(neg) - neg
    auc = float((pos * (below + neg / 2)).sum() / max(pos.sum() * neg.sum(), 1))
    kept, good = np.cumsum(all_[::-1]), np.cumsum(pos[::-1])
    rows = [dict(at_least=float(t), kept=float(k / kept[-1]), right=float(g / k)) for t, k, g in zip(u[::-1], kept, good)]
    return dict(auc=auc, kept_at_99=max([q['kept'] for q in rows if q['right'] >= 0.99], default=0.0), curve=rows)


def agreement(pairs, near_of):
    """near_of: per run (difference of the numbers from BASE at every point, has a surface). One result per kind and pooled."""
    out, pooled = {}, []
    for name, (A, B, right) in pairs.items():
        score = np.zeros((2, len(A)))
        for D, has in near_of:
            both = has[A] & has[B]
            same = both & (D[A] == D[B])
            score[0] += same  # a run without a surface there does not agree
            score[1] += same + 0.5 * ~both  # ... or says nothing
        out[name] = dict(strict=curve(score[0], right), neutral=curve(score[1], right), right=float(right.mean()))
        pooled.append((score, right))
    score, right = np.concatenate([p[0] for p in pooled], 1), np.concatenate([p[1] for p in pooled])
    out['all kinds pooled'] = dict(
        strict=curve(score[0], right), neutral=curve(score[1], right), right=float(right.mean())
    )
    return out


def agree(a):
    t0 = time.time()
    folder, s = opened(a, a.work[0])
    base = winding.Solved(s)
    named = dict(q.split('=', 1) for q in a.work[1:])
    inputs = {n: winding.Solved(opened(a, w)[1]) for n, w in named.items()}
    noisy = {}
    for i in range(1, a.runs + 1):
        f = np.load(s.file(f'disturbed{i}.npz'))
        noisy[f'disturbed{i}'] = winding.Solved(s, {k: f[str(k)] for k in range(s.n)})
    t = papyrus.tiles(folder, s)
    on = t['contrast'][t['tile']] > papyrus.CLEAR
    W, _, near = base(t['P'])
    pairs = pair_points(t, on, W, near)
    check = papyrus.pairs(t, on, W, near)
    for k, (A, _, right) in pairs.items():
        assert len(A) == check[k]['pairs'] and abs(right.mean() - check[k]['right']) < 1e-12, k
    out = dict(height=a.height, slabs=a.slabs, agreement={}, vote={}, offsets={}, patches_disagree={})
    every = {**inputs, **noisy}
    voters = Voters(base, list(every.values()))
    D, has = voters.steps(t['P'])[3:]
    at = {n: (D[i], has[i]) for i, n in enumerate(every)}
    out['offsets'] = {n: int(o) for n, o in zip(every, voters.offset)}
    pd, ph = voters.steps(voters.C)[3:]
    for i, n in enumerate(every):
        out['patches_disagree'][n] = dict(differs=float((pd[i] != 0)[ph[i]].mean()), no_surface=float(1 - ph[i].mean()))
    groups = dict(inputs=list(inputs), disturbed=list(noisy))
    groups['inputs and disturbed'] = list(every)
    groups.update({f'input {n} alone': [n] for n in inputs})
    groups.update({f'first {len(inputs)} disturbed': list(noisy)[: len(inputs)]})
    for g, names in groups.items():
        if not names:
            continue
        out['agreement'][g] = agreement(pairs, [at[n] for n in names])
        q = out['agreement'][g]['all kinds pooled']['strict']
        print(f'{g}: auc {q["auc"]:.4f}, kept at 99% right {q["kept_at_99"]:.4f}', flush=True)
    votes = {'vote of inputs': (list(inputs), None), 'vote of inputs, offsets by block': (list(inputs), BLOCK)}
    if 'nofibres' in inputs:
        votes['vote without the run without fibres'] = ([n for n in inputs if n != 'nofibres'], None)
    if noisy:
        votes['vote of disturbed'] = (list(noisy), None)
        votes['vote of disturbed, offsets by block'] = (list(noisy), BLOCK)
    for name, (names, block) in votes.items():
        v = Voters(base, [every[n] for n in names], block)
        r = scored(s, folder, v)
        Wv = v(v.C)[0]
        r['patches_moved'] = float(np.mean(Wv != v.steps(v.C)[0]))
        out['vote'][name] = r
        print(f'--- {name}: {100 * r["patches_moved"]:.2f}% of the patches moved')
        show(r)
    # the marks: for every patch, how many of the input runs give BASE's number
    v = Voters(base, list(inputs.values()))
    for k in range(s.n):
        _, _, _, D, has = v.steps(s.load('patches', k)['C'].astype(np.float64))
        np.savez_compressed(s.file(f'agreement{k:03d}.npz'), agree=((D == 0) & has).sum(0).astype(np.uint8), of=len(D))
    out.update(seconds=round(time.time() - t0), peak_gb=peak())
    write(a.name or f'G_agree_{a.height}_{a.slabs}', out)
    print('%d s, %.1f GB' % (out['seconds'], out['peak_gb']))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=('recto', 'disturbed', 'agree'))
    p.add_argument('height', type=int, choices=run.BOX)
    p.add_argument('work', nargs='+')
    p.add_argument('--slabs', type=int, default=1, choices=(1, 3))
    p.add_argument('--runs', type=int, default=5)
    p.add_argument('--root', default='data')
    p.add_argument('--name')
    a = p.parse_args()
    dict(recto=recto, disturbed=disturbed, agree=agree)[a.command](a)


if __name__ == '__main__':
    main()
