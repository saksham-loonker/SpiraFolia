"""How much more would the optimum cost if one part moved by one wrap against another?

Let x be optimal, U and R disjoint sets of nodes. Among all labellings with x_U + 1 and x_R (both fixed) there is a cheapest one
of the form x + 1_S. Proof: the energy g is L-natural convex, so g(p) + g(q) >= g((p - a) v q) + g(p ^ (q + a)) for a >= 0.
Take a minimiser y under the constraints and apply it with a = 1, p = y, q = x: the first term on the right is at least g(x),
so y' = y ^ (x + 1) costs no more than y and keeps the constraints. Then with a = 0, p = x, q = y': g(x ^ y') >= g(x), so
x v y' costs no more than y'. It lies between x and x + 1. Hence the margin is ONE minimum cut from U to R in the residual
graph of the last solve, and the cut is the weakest seam between the two. Lowering U against R is raising R against U.

The energy is convex along the difference of two nodes, so min(raise(a, b), raise(b, a)) is the cheapest way to get the
difference of their numbers wrong by any amount.
"""

import numpy as np
from .mincut import mincut
from .solve import SCALE

BIG = 1 << 40  # holds a node on its side of the cut


class Margins:
    def __init__(s, p, x):
        x = np.asarray(x, np.int64)
        S, gain = p.best_move(x)  # leaves the flow of the optimum in p.phi
        if gain:
            raise ValueError('margins need an optimal labelling')
        t = x[p.j] - x[p.i]
        R = np.where(t >= p.d, p.hi, -p.lo)
        F = np.where(t <= p.d, p.lo, -p.hi)
        phi = p.phi
        s.m = p.m
        s.un = np.rint(np.bincount(p.j, phi, p.m) - np.bincount(p.i, phi, p.m)).astype(np.int64)
        k = np.nonzero(R + F > 0)[0]
        s.i, s.j, s.cf, s.cr = p.i[k], p.j[k], (R - phi)[k].astype(np.int64), (F + phi)[k].astype(np.int64)

    def cut(s, up, hold):
        """Cheapest way to raise the nodes `up` by one with `hold` fixed: extra energy (integer units) and the set that moves."""
        up, hold = np.unique(up), np.unique(hold)
        un = s.un.copy()
        un[up] -= BIG
        un[hold] += BIG
        S, val, _ = mincut(s.m, s.i, s.j, s.cf, s.cr, un)
        return val + BIG * len(up), S  # the held terms add -BIG for every raised node

    def both(s, a, b):
        """Margin of the difference between two sets, in units of weight: the cheaper of the two directions."""
        return min(s.cut(a, b)[0], s.cut(b, a)[0]) / SCALE


def _job(k):
    M, q, big, anchor, rest = _STATE
    u = np.nonzero(q == k)[0]
    others = rest[q[rest] != k]
    a = M.both(u, anchor) if k != big else np.inf
    b = M.both(u, others) if len(others) else np.inf
    return a, b


def sheet_margins(M, q, size, large=2000, workers=4):
    """Margin of every sheet of at least `large` ridge points against the largest sheet and against all other large sheets.

    q: sheet of every node; size: ridge points of every node's sheet. Returns two arrays over sheets, nan below `large`."""
    global _STATE
    from multiprocessing import get_context

    n = int(q.max()) + 1
    total = np.zeros(n)
    total[q] = size
    ids = np.nonzero(total >= large)[0]
    big = int(total.argmax())
    _STATE = M, q, big, np.nonzero(q == big)[0], np.nonzero(total[q] >= large)[0]
    with get_context('fork').Pool(workers) as pool:  # the residual graph is shared, not copied
        r = pool.map(_job, ids, chunksize=1)
    anchor, rest = np.full(n, np.nan), np.full(n, np.nan)
    if r:
        anchor[ids], rest[ids] = np.array(r).T
    return anchor, rest
