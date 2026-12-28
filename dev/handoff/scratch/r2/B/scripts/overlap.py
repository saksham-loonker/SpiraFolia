import sys, numpy as np
sys.path.insert(0, '/tmp/claude-0/s/754604028403/scratchpad/wt/B/bench')
import spiralfit as sf
s = sf.region('/tmp/claude-0/s/754604028403/scratchpad/btest/paris4', 8704, 9088)
segs = list(sf.segment_points(sys.argv[1], s))
Q = np.concatenate([q for _, q, _ in segs])
rng = np.random.default_rng(0)
near = sf.near_patches(sys.argv[2], s, Q)
print('segments', len(segs), 'points', len(Q), 'within 3 voxels of a verified patch: %.3f' % near.mean())
for h, q, _ in segs:
    i = len(q); print(h, i)
