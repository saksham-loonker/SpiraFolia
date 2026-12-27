"""Minimum s-t cut by push-relabel, first phase only (enough for the cut, not the flow).

Unary terms are stored as excess (source arcs) and tcap (sink arcs), so the network has no explicit terminals.

Arc numbers and node numbers are int32 and capacities keep the type they are given in: int32 where the two capacities of
every relation add up to less than 2^31, which bounds every residual capacity. Excess and flow are int64.
"""

import numpy as np
import numba as nb


@nb.njit(cache=True)
def _build(m, i, j, cf, cr):
    """CSR arcs with reverse pointers. cf: capacity i->j, cr: capacity j->i."""
    n = len(i)
    ptr = np.zeros(m + 1, np.int64)
    for k in range(n):
        ptr[i[k] + 1] += 1
        ptr[j[k] + 1] += 1
    for v in range(m):
        ptr[v + 1] += ptr[v]
    pos = ptr[:-1].copy()
    to = np.empty(2 * n, np.int32)
    rc = np.empty(2 * n, cf.dtype)
    rev = np.empty(2 * n, np.int32)
    at = np.empty(n, np.int32)
    for k in range(n):
        a, b = pos[i[k]], pos[j[k]]
        if i[k] == j[k]:
            b += 1
        pos[i[k]] += 1
        pos[j[k]] += 1
        at[k] = a
        to[a] = j[k]
        rc[a] = cf[k]
        rev[a] = b
        to[b] = i[k]
        rc[b] = cr[k]
        rev[b] = a
    return ptr, to, rc, rev, at


@nb.njit(cache=True)
def _relabel(m, ptr, to, rc, rev, tcap, d, q):
    INF = m + 1
    h = t = 0
    for v in range(m):
        if tcap[v] > 0:
            d[v] = 1
            q[t] = v
            t += 1
        else:
            d[v] = INF
    while h < t:
        v = q[h]
        h += 1
        for e in range(ptr[v], ptr[v + 1]):
            u = to[e]
            if d[u] == INF and rc[rev[e]] > 0:
                d[u] = d[v] + 1
                q[t] = u
                t += 1


@nb.njit(cache=True)
def _run(m, ptr, to, rc, rev, ex, tcap):
    INF = m + 1
    d = np.empty(m, np.int64)
    q = np.empty(m, np.int64)
    cur = ptr[:-1].copy()
    ring = np.empty(m + 1, np.int64)
    inq = np.zeros(m, np.bool_)
    flow = 0
    rounds = 0
    while True:
        _relabel(m, ptr, to, rc, rev, tcap, d, q)
        rounds += 1
        cur[:] = ptr[:-1]
        h = t = cnt = 0
        inq[:] = False
        for v in range(m):
            if ex[v] > 0 and d[v] < INF:
                ring[t] = v
                t = (t + 1) % (m + 1)
                cnt += 1
                inq[v] = True
        if cnt == 0:
            break
        work = 0
        limit = 6 * m + len(to)
        while cnt > 0 and work < limit:
            v = ring[h]
            h = (h + 1) % (m + 1)
            cnt -= 1
            inq[v] = False
            while ex[v] > 0:
                if tcap[v] > 0 and d[v] == 1:
                    f = min(ex[v], tcap[v])
                    ex[v] -= f
                    tcap[v] -= f
                    flow += f
                    if ex[v] == 0:
                        break
                e = cur[v]
                while e < ptr[v + 1]:
                    u = to[e]
                    if rc[e] > 0 and d[v] == d[u] + 1:
                        f = min(ex[v], rc[e])
                        rc[e] -= f
                        rc[rev[e]] += f
                        ex[v] -= f
                        ex[u] += f
                        if not inq[u]:
                            ring[t] = u
                            t = (t + 1) % (m + 1)
                            cnt += 1
                            inq[u] = True
                        if ex[v] == 0:
                            break
                    e += 1
                cur[v] = e
                if ex[v] == 0:
                    break
                dm = 1 if tcap[v] > 0 else INF  # relabel
                for e in range(ptr[v], ptr[v + 1]):
                    if rc[e] > 0 and d[to[e]] + 1 < dm:
                        dm = d[to[e]] + 1
                work += ptr[v + 1] - ptr[v]
                d[v] = min(dm, INF)
                cur[v] = ptr[v]
                if d[v] >= INF:
                    break
    return flow, d, rounds


def network(m, i, j, cf, cr):
    """The arcs of the cut: CSR pointers, heads, residual capacities, reverse arcs and the forward arc of every relation."""
    assert len(i) < 2**30 and m < 2**31 - 1 and cf.dtype == cr.dtype
    return _build(m, i, j, cf, cr)


def cut(m, net, un):
    """Run the flow on a network (its residual capacities are changed). Returns the y mask and the best value."""
    ptr, to, rc, rev, _ = net
    ex = np.maximum(un, 0).astype(np.int64)
    tcap = np.maximum(-un, 0).astype(np.int64)
    neg = int(tcap.sum())
    flow, d, _ = _run(m, ptr, to, rc, rev, ex, tcap)
    return d <= m, int(flow) - neg


def mincut(m, i, j, cf, cr, un):
    """min over y in {0,1}^m of  sum un*y + sum cf (1-y_i) y_j + cr y_i (1-y_j).

    Returns the y mask, the best value (<= 0) and what is left of cf after the flow."""
    t = np.int32 if not len(cf) or int(np.max(cf)) + int(np.max(cr)) < 2**31 else np.int64
    net = network(m, i.astype(np.int32), j.astype(np.int32), cf.astype(t), cr.astype(t))
    y, val = cut(m, net, un)
    return y, val, net[2][net[4]]
