"""frac.py: share of the papyrus foreground (level 4, outer case blocks removed) inside test 1's y/x box."""
import sys, numpy as np
sys.path.insert(0, '/home/user/vesuviusmesh')
from foliation.io import Volume
from scipy import ndimage as nd
U='https://vesuvius-challenge-open-data.s3.amazonaws.com/PHerc0139/representations/predictions/surfaces/20250728140407-surface-20260413222639-surface-m7-L0-th0.2.zarr'
v=Volume(U,'4'); tot=ins=0
box=np.zeros((414,414),bool); box[2048//16:4864//16,1280//16:4992//16]=1
def run(z0,z1,name):
    T=I=0
    for z in range(z0,z1,256):
        a=v.read((z//16,0,0),(z//16+1,414,414))[0]>0
        case=nd.binary_dilation(nd.binary_opening(a,np.ones((5,5))),iterations=2)
        a&=~case; T+=a.sum(); I+=(a&box).sum()
    print(f'{name}: {I/T:.3f} of the papyrus foreground is inside the box')
run(3072,7936,'test 1 heights 3072..7936'); run(3072,9472,'25 slabs'); run(3072,10752,'30 slabs'); run(0,20974,'whole height (every 256 slices)')
