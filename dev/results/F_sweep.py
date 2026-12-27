import sys, json, numpy as np, time, resource
from functools import partial
sys.path[:0]=['/home/user/vesuviusmesh']
from foliation import fold, io, scroll
h=int(sys.argv[1]); base=sys.argv[2]; truthfile=sys.argv[3]
origin={9984:(9984,1216,1792),8320:(8320,1216,1792)}[h]; shape={9984:(256,5248,5888),8320:(256,4928,5760)}[h]
A=io.load_umbilicus('/home/user/data/paris4/umbilicus.json')
T=np.load(truthfile); p=np.load(base+'/patches000.npz')
rad=T['rad']; truth=T['truth']
unc=np.abs(rad)<=0.5; k=(truth!=0)&unc
for opt in sys.argv[4:]:
    t=time.time()
    F=fold.Field(origin,shape,partial(scroll._moved,A,np.array(origin)),fold.options(opt))
    f=F.faces(p['C'].astype(float),p['N'].astype(float))
    ax=np.where(rad>0,1,-1)
    new=np.where(unc&(f!=0),f,T['base'])
    bins={f'{a:.1f}':int(((new!=truth)&(truth!=0)&(np.abs(rad)>=a)&(np.abs(rad)<a+0.1)).sum()) for a in (0,.1,.2,.3,.4)}
    print(json.dumps(dict(opt=opt,unclear_on_segments=int(k.sum()),baseline_wrong=int((k&(T['base']!=truth)).sum()),method_wrong=int((k&(new!=truth)).sum()),
        axis_alone_wrong=int((k&(ax!=truth)).sum()),flipped_vs_baseline=int((new!=T['base']).sum()),wrong_by_abs_cos=bins,seconds=round(time.time()-t))),flush=True)
print('peak %.1f GB'%(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6))
