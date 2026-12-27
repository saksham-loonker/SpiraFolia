"""Does a low margin predict a wrong number?

    FOLIATION_MARGIN=1 python dev/run.py HEIGHT WORK --root ROOT ...    then
    python dev/margin_eval.py HEIGHT WORK --root ROOT

The pairs are those of bench/papyrus.py (same points, same sampling), a random draw of --per pairs of every kind. A pair is right
if the difference of its two wrap numbers is. Scores compared: the margin of the difference (two cuts), the margins of the two
sheets against the largest sheet (two cuts per sheet), in how many of five solves with every weight multiplied by exp(0.7 n)
the difference is the same, and, as a floor, the distance of the two points. References are used for this scoring only.
Writes dev/results/margin_NAME.json."""

import argparse
import json
import os
import sys
import time
from multiprocessing import get_context

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'bench')]
import numpy as np  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402
from scipy.stats import rankdata  # noqa: E402
import papyrus  # noqa: E402
import winding  # noqa: E402
from foliation import io  # noqa: E402
from foliation.margin import Margins  # noqa: E402
from foliation.scroll import Scroll  # noqa: E402
from foliation.solve import SCALE, Problem  # noqa: E402


def sample(t, on, W, near, n=4000000):
    """The pairs of papyrus.pairs: indices into the points on papyrus, their error and distance, and one mask per kind."""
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
    masks = {
        name: both & (d > a) & (d < b) & (dv >= lo) & (dv < hi) for name, (a, b, lo, hi) in papyrus.KINDS.items()
    }
    return np.nonzero(k)[0][A], np.nonzero(k)[0][B], e[A] == e[B], d, masks


def auc(score, right):
    r, n = rankdata(score), int(right.sum())
    m = len(right) - n
    return float((r[right].sum() - n * (n + 1) / 2) / (n * m)) if n and m else None


def kept(score, right, level):
    """Largest share of pairs, all with a score above one threshold, of which at least `level` are right."""
    o = np.argsort(-score, kind='stable')
    s, c = score[o], np.cumsum(right[o]) / np.arange(1, len(o) + 1)
    end = np.r_[s[1:] != s[:-1], True] & (c >= level)
    return float((np.nonzero(end)[0].max() + 1) / len(o)) if end.any() else 0.0


def measures(score, right, kind):
    out = dict(
        auc=auc(score, right),
        auc_by_kind={str(k): auc(score[kind == k], right[kind == k]) for k in np.unique(kind)},
        kept_99=kept(score, right, 0.99),
        kept_98=kept(score, right, 0.98),
        kept_95=kept(score, right, 0.95),
    )
    o = np.lexsort((np.random.default_rng(0).random(len(score)), score))  # ties in random order
    out['deciles'] = [
        dict(low=float(score[q].min()), high=float(score[q].max()), right=float(right[q].mean()))
        for q in np.array_split(o, 10)
    ]
    return out


def _pair(ab):
    a, b = ab
    return _M.both([a], [b])


def _sheet(k):
    u = np.nonzero(_SHEET == k)[0]
    return np.inf if k == _BIG else _M.both(u, np.nonzero(_SHEET == _BIG)[0])


def main():
    global _M, _SHEET, _BIG
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('height', type=int, choices=(8320, 9984))
    ap.add_argument('work')
    ap.add_argument('--root', default='data')
    ap.add_argument('--per', type=int, default=2000)
    ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args()
    folder = f'{a.root}/paris4'
    with open(f'{a.work}/region.json') as f:
        m = json.load(f)
    assert m['origin'][0] == a.height
    s = Scroll(
        m['path'],
        m['origin'],
        m['shape'],
        io.load_umbilicus(f'{folder}/umbilicus.json'),
        a.work,
        m['level'],
        second=m.get('second'),
        log=None,
    )
    q = np.load(f'{a.work}/problem.npz')
    p = Problem.raw(len(q['x']), q['i'], q['j'], q['d'], q['lo'], q['hi'])
    p.phi = q['phi']
    x, sheet, cnt = q['x'].astype(np.int64), q['sheet'], q['cnt']
    t = papyrus.tiles(folder, s)
    on = t['contrast'][t['tile']] > papyrus.CLEAR
    W, _, near = winding.Solved(s)(t['P'])
    # the node of the patch that gives every point its number: the same lookup with 10 * node in place of the number
    N = winding.Solved(s, {k: 10 * q[f'node{k}'] for k in range(s.n)})(t['P'])[0]
    node = np.rint(N / 10).astype(np.int64)
    A, B, right, dist, masks = sample(t, on, W, near)
    everything = {k: dict(right=float(right[v].mean()), pairs=int(v.sum())) for k, v in masks.items()}
    print('all pairs, as papyrus.py:', {k: round(v['right'], 4) for k, v in everything.items()})
    rng = np.random.default_rng(1)
    pick = [rng.choice(np.nonzero(v)[0], min(a.per, int(v.sum())), False) for v in masks.values()]
    kind = np.repeat(list(masks), [len(v) for v in pick])
    pick = np.concatenate(pick)
    A, B, right, dist = node[A[pick]], node[B[pick]], right[pick], dist[pick]
    times = {}
    t0 = time.time()
    _M = Margins(p, x)
    _SHEET = sheet
    _BIG = int(np.bincount(sheet, cnt).argmax())
    times['residual_graph'] = time.time() - t0

    pairs, back = np.unique(np.sort(np.c_[A, B], 1), axis=0, return_inverse=True)
    apart = pairs[:, 0] != pairs[:, 1]
    t0 = time.time()
    for u, v in pairs[apart][:20]:
        _M.both([u], [v])
    times['one_pair_margin_single_core'] = (time.time() - t0) / 20
    direct = np.full(len(pairs), np.inf)  # one group: it cannot be split
    t0 = time.time()
    with get_context('fork').Pool(a.workers) as pool:
        direct[apart] = pool.map(_pair, pairs[apart].tolist(), chunksize=8)
        times['pair_margins'] = time.time() - t0
        times['pair_margins_count'] = int(apart.sum())
        sa, sb = sheet[A], sheet[B]
        ids = np.unique(np.r_[sa, sb])
        t0 = time.time()
        value = np.array(pool.map(_sheet, ids.tolist(), chunksize=1))
        times['sheet_margins'] = time.time() - t0
        times['sheet_margins_count'] = len(ids)
    print('pair margins', times, flush=True)
    direct = direct[back.ravel()]
    of = lambda v: value[np.searchsorted(ids, v)]
    by_sheet = np.where(sa == sb, np.inf, np.minimum(of(sa), of(sb)))

    agree = np.zeros(len(A))
    times['disturbed_solves'] = []
    changed = []
    for seed in range(5):
        t0 = time.time()
        f = np.exp(0.7 * np.random.default_rng(100 + seed).standard_normal(len(p.i)))
        d = Problem.raw(
            p.m, p.i, p.j, p.d, np.rint(p.lo * f).astype(np.int64), np.rint(p.hi * f).astype(np.int64)
        )
        y = d.solve(x, max_steps=2000)  # from the optimum, which is much faster than from nothing
        assert d.optimal
        times['disturbed_solves'].append(time.time() - t0)
        agree += y[B] - y[A] == x[B] - x[A]
        changed.append(float(np.mean(y[B] - y[A] != x[B] - x[A])))
        print(f'disturbed solve {seed}: {times["disturbed_solves"][-1]:.0f} s, {d.steps} cuts', flush=True)

    scores = dict(pair_margin=direct, sheet_margin=by_sheet, five_solves=agree, nearness=-dist)
    out = dict(
        height=a.height,
        work=os.path.basename(os.path.abspath(a.work)),
        nodes=p.m,
        relations=len(p.i),
        sampled=len(A),
        right=float(right.mean()),
        right_by_kind={k: float(right[kind == k].mean()) for k in masks},
        all_pairs=everything,
        same_group=float(np.mean(A == B)),
        same_sheet=float(np.mean(sa == sb)),
        pairs_changed_in_disturbed=changed,
        seconds=times,
        scores={n: measures(v, right, kind) for n, v in scores.items()},
        right_by_agreement={int(c): [float(right[agree == c].mean()), int((agree == c).sum())] for c in np.unique(agree)},
    )
    name = f'margin_{out["work"]}'
    os.makedirs(f'{HERE}/results', exist_ok=True)
    with open(f'{HERE}/results/{name}.json', 'w') as f:
        json.dump(out, f, indent=1)
    np.savez_compressed(f'{a.work}/{name}.npz', right=right, kind=kind, **scores)
    for n, v in out['scores'].items():
        print(f'{n:13} AUC {v["auc"]:.4f}  kept at 99% {v["kept_99"]:.4f}  98% {v["kept_98"]:.4f}  95% {v["kept_95"]:.4f}')
    print('pairs right %.4f of %d' % (out['right'], out['sampled']))


if __name__ == '__main__':
    main()
