"""Scoring only: count flipped patches and compare them with where the baseline is wrong.
usage: count.py HEIGHT BASEWORK METHODWORK"""
import json, sys, numpy as np
from scipy.spatial import cKDTree
sys.path[:0] = ['/home/user/vesuviusmesh', '/home/user/vesuviusmesh/bench']
import papyrus, winding as w
from foliation import io
from foliation.graph import CLEAR
from foliation.scroll import Scroll

base, meth = sys.argv[2], sys.argv[3]
folder = '/home/user/data/paris4'
axis = io.load_umbilicus(folder + '/umbilicus.json')
m = json.load(open(base + '/region.json'))
s = Scroll(m['path'], m['origin'], m['shape'], axis, base, m['level'], second=m.get('second'), log=None)
p = s.load('patches', 0)
C, N, cnt = p['C'].astype(float), p['N'].astype(float), p['cnt'].astype(float)
N /= np.linalg.norm(N, axis=1)[:, None]
a = s.load('relations', 0)['sign']
b = np.load(meth + '/relations000.npz')['sign']
out = s.axis.offset(C)
rad = np.einsum('ij,ij->i', N[:, 1:], out) / np.maximum(np.linalg.norm(out, axis=1), 1e-6)
unclear = np.abs(rad) <= CLEAR
flip = a != b
r = dict(patches=len(C), unclear=int(unclear.sum()), flipped=int(flip.sum()), flipped_unclear=int((flip & unclear).sum()),
         flipped_share_of_surface=float(cnt[flip].sum() / cnt.sum()),
         flipped_by_abs_cosine={f'{l:.1f}-{l+0.1:.1f}': [int((flip & (np.abs(rad) >= l) & (np.abs(rad) < l + 0.1)).sum()), int(((np.abs(rad) >= l) & (np.abs(rad) < l + 0.1)).sum())] for l in np.arange(0, 1, 0.1)})

t = papyrus.tiles(folder, s)
on = t['contrast'][t['tile']] > papyrus.CLEAR
P = t['P']
solved = w.Solved(s)
W, _, near = solved(P)
# the patch each point is read from, as w.Solved does it
tree = cKDTree(C)
d, i = tree.query(P, k=4, distance_upper_bound=9.0, workers=4)
i = np.minimum(i, len(C) - 1)
h = np.abs(np.einsum('abc,abc->ab', P[:, None] - C[i], p['N'].astype(float)[i]))
h[~np.isfinite(d)] = 99
at = i[np.arange(len(P)), h.argmin(1)]

# 1. which side is really out, from the normals of the hand-made segments (on papyrus only)
ontree = cKDTree(P[on])
votes = np.zeros(len(C))
for name in w.HAND:
    g = papyrus.segment(folder, name, s)
    if g is None:
        continue
    A, Nr, v, inner = g
    Q, Nq = A[inner], Nr[inner]
    o = s.axis.offset(Q)
    Nq = Nq * (1 if np.median(np.einsum('ij,ij->i', Nq[:, 1:], o) / np.linalg.norm(o, axis=1)) > 0 else -1)
    k = ontree.query(Q, distance_upper_bound=1.0)[0] < 1.0
    Q, Nq = Q[k], Nq[k]
    if not len(Q):
        continue
    d, i = tree.query(Q, k=4, distance_upper_bound=6.0, workers=4)
    i = np.minimum(i, len(C) - 1)
    h = np.abs(np.einsum('abc,abc->ab', Q[:, None] - C[i], N[i]))
    h[~np.isfinite(d)] = 99
    j = h.argmin(1)
    q = np.arange(len(Q))
    ok = h[q, j] < 2.0
    j = i[q, j]
    c = np.einsum('ij,ij->i', Nq, N[j])
    ok &= np.abs(c) > 0.8
    np.add.at(votes, j[ok], np.sign(c[ok]))
k = votes != 0
truth = np.sign(votes)
np.savez(meth + '/truth.npz', truth=truth, base=a, meth=b, rad=rad)
def sides(sel):
    sel = sel & k
    return dict(patches=int(sel.sum()), baseline_wrong_side=int((sel & (a != truth)).sum()), method_wrong_side=int((sel & (b != truth)).sum()))
r['sides_on_segments'] = dict(all=sides(np.ones(len(C), bool)), unclear=sides(unclear), clear=sides(~unclear), flipped=sides(flip))

# 2. where the baseline is wrong
wrong = np.zeros(len(P), bool)
use = np.zeros(len(P), bool)
for hh in np.unique(t['h']):
    g = on & (t['h'] == hh) & np.isfinite(t['v']) & near
    if g.sum() < 300:
        continue
    e = np.rint(W[g] - t['v'][g]).astype(int)
    u, c = np.unique(e, return_counts=True)
    wrong[g] = e != u[c.argmax()]
    use |= g
wt = t['weight']
share = lambda sel: float((wt * (sel & use)).sum() / max((wt * use).sum(), 1e-9))
fp = flip[at]
ftree = cKDTree(C[flip]) if flip.any() else None
nearflip = ftree.query(P, distance_upper_bound=40, workers=4)[0] < 40 if ftree else np.zeros(len(P), bool)
r['reference_points'] = dict(scored=int(use.sum()), baseline_wrong_share=share(wrong),
    on_flipped_patch_share=share(fp), wrong_among_on_flipped=float((wt * (wrong & fp & use)).sum() / max((wt * (fp & use)).sum(), 1e-9)),
    wrong_among_others=float((wt * (wrong & ~fp & use)).sum() / max((wt * (~fp & use)).sum(), 1e-9)),
    wrong_points_on_flipped=float((wt * (wrong & fp & use)).sum() / max((wt * (wrong & use)).sum(), 1e-9)),
    wrong_points_within_40_of_a_flip=float((wt * (wrong & nearflip & use)).sum() / max((wt * (wrong & use)).sum(), 1e-9)),
    all_points_within_40_of_a_flip=share(nearflip))
print(json.dumps(r, indent=1))
