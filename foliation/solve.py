"""Globally optimal integer layer indices.

    minimise   sum_cont  w |x_j - x_i - d|  +  sum_stack  w ( a max(0, 1 - (x_j - x_i)) + b max(0, (x_j - x_i) - 1) )

Every term is convex in an integer difference, so the energy is L-natural convex: a labelling that no single
"add 1 (or subtract 1) on some subset of nodes" move improves is a GLOBAL minimum (Murota), and the best such move is
one minimum cut (Bioucas-Dias & Valadao, PUMA).  The flow of each cut is carried over to the next.
"""

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import cg
from .mincut import mincut

SCALE = 20000  # integer capacities


class Problem:
    @classmethod
    def raw(cls, m, i, j, d, lo, hi):
        p = cls.__new__(cls)
        p.m = m
        p.i, p.j, p.d, p.lo, p.hi = i, j, d, lo, hi
        return p

    def contract(self, group, n):
        """The same energy restricted to labellings that are constant on every group."""
        i, j = group[self.i], group[self.j]
        k = i != j
        i, j, d, lo, hi = i[k], j[k], self.d[k], self.lo[k], self.hi[k]
        f = i > j  # canonical direction: x_j - x_i, i < j
        i, j, d, lo, hi = (
            np.where(f, j, i),
            np.where(f, i, j),
            np.where(f, -d, d),
            np.where(f, hi, lo),
            np.where(f, lo, hi),
        )
        key = (i.astype(np.int64) * n + j) * 8 + (d + 3)
        u, inv = np.unique(key, return_inverse=True)
        ij = u // 8
        return Problem.raw(
            n,
            ij // n,
            ij % n,
            u % 8 - 3,
            np.bincount(inv, lo, len(u)).astype(np.int64),
            np.bincount(inv, hi, len(u)).astype(np.int64),
        )

    def __init__(self, m, ci, cj, cw, cd, si, sj, sw, a=1.0, b=0.001, sc=0):
        self.m = m
        self.i = np.r_[ci, si].astype(np.int64)
        self.j = np.r_[cj, sj].astype(np.int64)
        ns = len(si)
        self.d = np.r_[
            np.asarray(cd, np.int64), np.zeros(ns, np.int64) + 1 + sc
        ]  # the kink (sc: index jump where a stacking pair straddles the cut)
        self.lo = np.rint(SCALE * np.r_[cw, a * np.asarray(sw)]).astype(np.int64)  # slope below the kink
        self.hi = np.rint(SCALE * np.r_[cw, b * np.asarray(sw)]).astype(np.int64)  # slope above the kink
        k = (self.i != self.j) & (self.lo + self.hi > 0)
        self.i, self.j, self.d, self.lo, self.hi = (v[k] for v in (self.i, self.j, self.d, self.lo, self.hi))

    def theta(self, t):
        r = t - self.d
        return np.where(r < 0, -r * self.lo, r * self.hi)

    def energy(self, x):
        return int(self.theta(x[self.j] - x[self.i]).sum())

    def warm(self, iters=12, x=None):
        """IRLS on the real relaxation, rounded."""
        m = self.m
        x = np.zeros(m) if x is None else x.astype(float)
        nc, comp = connected_components(coo_matrix((np.ones(len(self.i)), (self.i, self.j)), (m, m)), directed=False)
        w = np.maximum(self.lo, self.hi) / SCALE
        for it in range(iters):
            r = x[self.j] - x[self.i] - self.d
            if it:
                w = np.where(r < 0, self.lo, self.hi) / SCALE / np.maximum(np.abs(r), 0.05) + 1e-6
            A = coo_matrix((np.r_[w, w], (np.r_[self.i, self.j], np.r_[self.j, self.i])), (m, m)).tocsr()
            dg = np.asarray(A.sum(1)).ravel() + 1e-6
            rhs = np.bincount(self.j, w * self.d, m) - np.bincount(self.i, w * self.d, m)
            L = diags(dg) - A
            M = diags(1 / dg)
            x, _ = cg(L, rhs, x0=x, rtol=1e-3, maxiter=300, M=M)
        x -= np.bincount(comp, x, nc)[comp] / np.maximum(np.bincount(comp, minlength=nc)[comp], 1)
        return x

    def best_move(self, x):
        """The subset S minimising E(x + 1_S), by one minimum cut. Returns (S mask, gain >= 0).

        phi holds one slope per relation, always inside the subdifferential of its term at x. It is the flow of the cut, and
        since a cut edge is saturated it stays valid after the move, so the next cut continues where this one stopped."""
        t = x[self.j] - x[self.i]
        R = np.where(t >= self.d, self.hi, -self.lo)
        F = np.where(t <= self.d, self.lo, -self.hi)  # cost if only j moves / only i moves
        phi = np.clip(self.phi, -F, R) if getattr(self, 'phi', None) is not None else np.clip(0, -F, R)
        un = np.rint(np.bincount(self.j, phi, self.m) - np.bincount(self.i, phi, self.m)).astype(np.int64)
        k = np.nonzero(R + F > 0)[0]
        S, val, rest = mincut(self.m, self.i[k], self.j[k], (R - phi)[k], (F + phi)[k], un)
        phi[k] = R[k] - rest
        self.phi = phi
        return (S, -val) if val < 0 else (np.zeros(self.m, bool), 0)

    def solve(self, x=None, max_steps=400, log=None):
        """Moves until no cut improves. The energy depends on differences only, so lowering a subset equals raising the rest: one failed cut proves optimality."""
        x = np.rint(self.warm() if x is None else x).astype(np.int64)
        E = self.energy(x)
        self.optimal = False
        self.steps = 0
        while not self.optimal and self.steps < max_steps:
            S, gain = self.best_move(x)
            self.steps += 1
            self.optimal = gain == 0
            if gain:
                x = x + S
                E2 = self.energy(x)
                assert E2 == E - gain, (E, E2, gain)
                if log:
                    log(f'  cut {self.steps:3d} moved {int(min(S.sum(), self.m - S.sum())):7d}  E {E} -> {E2}')
                E = E2
        return x


def cascade(C, ci, cj, cw, cd, si, sj, sizes, wmin=0.3):
    """Patches that share a coarse cell and touch firmly move together. A group that is stacked on itself is split at the next
    smaller cell size, after the last size into single patches."""
    m = len(C)
    g = np.arange(m)
    left = np.ones(m, bool)
    firm = (cw > wmin) & (cd == 0)
    off = m
    for size in sizes:
        q = (C // size).astype(np.int64)
        q = (q[:, 0] << 42) | (q[:, 1] << 21) | q[:, 2]
        k = firm & left[ci] & left[cj] & (q[ci] == q[cj])
        n, h = connected_components(coo_matrix((np.ones(k.sum(), np.int8), (ci[k], cj[k])), (m, m)), directed=False)
        bad = np.zeros(n, bool)
        t = h[si] == h[sj]
        bad[h[si[t]]] = True
        ok = left & ~bad[h]
        g[ok] = off + h[ok]
        off += n
        left &= ~ok
    return np.unique(g, return_inverse=True)[1]


def solve_multilevel(p, C, g, sizes=(48, 24), log=None):
    """Coarse to fine; the last level is the full problem, so its failed move still certifies the global optimum."""
    x = None
    for size in sizes:
        q = cascade(C, g.ci, g.cj, g.cw, g.cd, g.si, g.sj, (size,))
        n = int(q.max()) + 1
        c = p.contract(q, n)
        if x is not None:
            x = np.rint(np.bincount(q, x, n) / np.bincount(q, minlength=n))
        if log:
            log(f' level {size}: {n} nodes, {len(c.i)} relations')
        x = c.solve(x, log=log)[q]
    return p.solve(x, log=log)


def layers(s, regraph, a=1.0, b=0.001, axis=None, settle=8000, log=None):
    """Graph, problem, optimal layer indices, sheets and the ridge patches worth meshing.

    A second pass lets the stacking relations of a sheet with fewer than `settle` ridge points count in proportion to
    its size. Debris wedged between two wraps then no longer outvotes a large sheet; if it ends up on an index that is
    already taken, it is left out of the mesh. If the direction of winding is unknown (axis.hand None) both are tried on the
    coarsest level and the one the data contradict less is solved in full."""

    def problem(g):
        return Problem(g.m, g.ci, g.cj, g.cw, g.cd, g.si, g.sj, g.sw, a, b, g.sc)

    if axis is not None and axis.hand is None:
        E = {}
        for h in (1, -1):
            axis.hand = h
            g = regraph(axis)
            p = problem(g)
            q = cascade(s.C, g.ci, g.cj, g.cw, g.cd, g.si, g.sj, (48,))
            c = p.contract(q, int(q.max()) + 1)
            E[h] = p.energy(c.solve()[q])
        axis.hand = min(E, key=E.get)
        if log:
            log(f'direction of winding: {axis.hand:+d} (energy {E[1]} for +1, {E[-1]} for -1)')
    g = regraph(axis)
    p = problem(g)
    x = solve_multilevel(p, s.C, g, log=log)
    first = p.optimal
    size = lambda x: (lambda q: (q, np.bincount(q, s.cnt)[q]))(sheets(g.m, g.ci, g.cj, g.cd, g.cw, x, 0.05))
    q, n = size(x)
    if settle:
        f = np.minimum(n / settle, 1.0)
        w = g.sw
        g.sw = w * f[g.si] * f[g.sj]
        r = problem(g)
        r.phi = p.phi if len(r.i) == len(p.i) else None
        p = r
        x = p.solve(x, log=log)
        p.optimal &= first
        g.sw = w
        q, n = size(x)
    bad = x[g.sj] - x[g.si] < 1 + g.sc
    bad &= g.sw > 0.3
    loose = np.zeros(int(q.max()) + 1, bool)
    for i in (g.si[bad], g.sj[bad]):
        loose[q[i[n[i] < settle]]] = True
    return g, p, x, q, ~loose[q]


def sheets(m, ci, cj, cd, cw, x, wmin=0.0):
    """Connected sheets: continuity edges the optimum kept."""
    k = (x[cj] - x[ci] == cd) & (cw > wmin)
    return connected_components(coo_matrix((np.ones(k.sum(), np.int8), (ci[k], cj[k])), (m, m)), directed=False)[1]
