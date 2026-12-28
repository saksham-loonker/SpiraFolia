import numpy as np,tifffile
R='/tmp/claude-0/s/754604028403/scratchpad/p4/ref/'; Z,Y,X,W=(tifffile.imread(R+f+'.tif') for f in ('z','y','x','windings')); print(Z.shape,Z.dtype,W.dtype); ok=W>=10; print('valid',(Z>0).mean(),'labelled',ok.mean())
for H in (512,768):
    for z in (8320,10112): k=(Z>=z)&(Z<z+H)&(Z>0); print(z,H,'y',np.percentile(Y[k],[0,.1,99.9,100]).round(),'x',np.percentile(X[k],[0,.1,99.9,100]).round(),'nodes',k.sum(),'windings',np.unique(W[k&ok]).min(),np.unique(W[k&ok]).max())
r=Z.shape[0]//2; print('z along the middle row',Z[r,::8000].round(),'z along a column',Z[::200,20000].round())
