"""bbox.py: bounding box (full-resolution voxels) of the papyrus foreground, outer case blocks removed, every 256 slices, level 4."""
import sys, numpy as np
sys.path.insert(0, '/home/user/vesuviusmesh')
from foliation.io import Volume
from scipy import ndimage as nd
U='https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/representations/predictions/surfaces/20250728140407-surface-20260413222639-surface-m7-L0-th0.2.zarr'
v=Volume(U,'4'); lo=[1e9,1e9]; hi=[0,0]; n=[]
for z in range(0,20974,256):
    a=v.read((z//16,0,0),(z//16+1,414,414))[0]>0
    a&=~nd.binary_dilation(nd.binary_opening(a,np.ones((5,5))),iterations=2)
    lab,m=nd.label(nd.binary_dilation(a,iterations=2))
    if not m: continue
    s=nd.sum(a,lab,range(1,m+1)); big=np.isin(lab,1+np.nonzero(s>0.05*s.max())[0])&a
    y,x=np.nonzero(big); n.append(len(y))
    lo=[min(lo[0],y.min()*16),min(lo[1],x.min()*16)]; hi=[max(hi[0],y.max()*16+16),max(hi[1],x.max()*16+16)]
print('papyrus bbox y',lo[0],hi[0],'x',lo[1],hi[1],' mean foreground per slice (level 4 px)',np.mean(n),' test-1 heights mean',np.mean(n[12:31]))
