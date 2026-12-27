import sys, numpy as np
S=sys.argv[1]; sys.path.insert(0,S+'/wt/D/dev/projD')
import rays, points, map as maps
for z in (8320,9984):
    s=points.scroll(S,z); G=list(points.grids('foliation',f'{S}/p4/out{z}',s))
    t=dict(np.load(f'pts{z}.npz')); on=t['on']&np.isfinite(t['v'])
    a=maps.offsets(t,t['ours_W'],t['ours_near'],on); g=on&np.isfinite(a); who=t['ours_who']
    heavy=rays.heaviest_rising
    for name,dz,join,eq in (('DZ 4, join 12',4,12.0,False),('join 12, equal numbers allowed',8,12.0,True),('DZ 2, join 8',2,8.0,False)):
        rays.DZ,rays.JOIN=dz,join
        rays.heaviest_rising=(lambda n,w: heavy_eq(n,w)) if eq else heavy
        def heavy_eq(n,w):
            best,prev=w.astype(float).copy(),np.full(len(n),-1)
            for i in range(1,len(n)):
                u=np.nonzero(n[:i]<=n[i])[0]
                if len(u):
                    j=u[best[u].argmax()]; best[i]+=best[j]; prev[i]=j
            keep=np.zeros(len(n),bool); i=int(best.argmax())
            while i>=0: keep[i]=True; i=prev[i]
            return keep
        # equal numbers allowed: the quick test in flags() must not skip rays
        print(z,name,flush=True)
        F=rays.flags(s,G)
        fl=np.zeros(len(a),bool)
        for sid,f in enumerate(F):
            m=who[:,0]==sid; fl[m]=f[who[m,1],who[m,2]]
        for nm,k in (('flagged',g&fl),('not flagged',g&~fl)):
            print(f'    {nm:12} {k.sum():8d} wrong {(a[k]!=0).sum():7d} ({100*(a[k]!=0).mean():.2f}%)',flush=True)
