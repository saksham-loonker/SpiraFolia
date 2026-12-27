"""box.py: at level 4 of the prediction, how much of each 256-slice slab's foreground lies inside the test-1 y/x box."""
import sys, numpy as np
sys.path.insert(0, '/home/user/vesuviusmesh')
from foliation.io import Volume
U='https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/representations/predictions/surfaces/20250728140407-surface-20260413222639-surface-m7-L0-th0.2.zarr'
v=Volume(U,'4'); f=16
print('level 4 shape', v.shape)
a=v.read((3072//f,0,0),(10752//f, v.shape[1], v.shape[2])) > 0
y0,x0,h,w=2048//f,1280//f,2816//f,3712//f
for k in range(30):
    s=a[k*16:(k+1)*16]
    any_=s.any(0); ys,xs=np.nonzero(any_)
    ins=s[:,y0:y0+h,x0:x0+w].sum()
    print(f'slab {k:2d} z {3072+256*k:5d}: inside {ins/s.sum():.4f}  foreground y {ys.min()*f}..{(ys.max()+1)*f} x {xs.min()*f}..{(xs.max()+1)*f}  voxels_in_box {ins}')
