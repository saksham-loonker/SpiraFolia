import tifffile,glob,sys,numpy as np,os
S=sys.argv[1]
for z in (8320,9984):
    c=np.zeros(5)
    for f in glob.glob(S+'/projD/jurycorr/corrections/paris4/sheetwalk/*.tif'):
        n=os.path.basename(f)[:-4]
        zz=tifffile.imread(f'{S}/pub/sw/p4/PHercParis4/windings/{n}/z.tif')
        m=tifffile.imread(f)[(zz>=z)&(zz<z+768)]
        c+=(m.size,(m==127).sum(),(m==0).sum(),(np.abs(m.astype(int))==1).sum(),((np.abs(m.astype(int))>1)&(m!=127)).sum())
    print(z,'nodes %d no-answer %.3f zero %.3f |1| %.3f >1 %.3f'%(c[0],*(c[1:]/c[0])))

sys.path.insert(0,S+'/wt/D'); sys.path.insert(0,S+'/wt/D/dev/projD')
import points
s=points.scroll(S,9984)
tot=np.zeros(3); ang=np.zeros(10); allang=np.zeros(10)
for n in ['w020','w040','w060','w080','w100']:
    d=f'{S}/pub/sw/p4/PHercParis4/windings/{n}'
    g=np.stack([tifffile.imread(f'{d}/{c}.tif') for c in 'zyx'],-1).astype(float); ok=(g>0).all(-1); g=g-s.origin
    fx=points.corrected(d,g,ok,s,int(n[1:]),S+'/projD/jurycorr/corrections/paris4/sheetwalk')
    box=ok&(g[...,0]>=0)&(g[...,0]<768)
    turn=s.axis.turn(np.where(ok[...,None],g,0.))%1
    delta=np.where(ok,np.rint(fx-turn),np.nan)-int(n[1:])
    m=box[:,1:]&box[:,:-1]; j=m&(np.diff(delta,axis=1)!=0)
    u,c=np.unique(delta[box],return_counts=True)
    print(n,'pairs',m.sum(),'jumps',j.sum(),'top deltas',sorted(zip(c,u),reverse=True)[:5])
    ang+=np.histogram(turn[:,1:][j],10,(0,1))[0]; allang+=np.histogram(turn[:,1:][m],10,(0,1))[0]
print('jump angle hist',ang.astype(int),'all',allang.astype(int))
