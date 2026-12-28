import json,numpy as np
R=[]
for f in ('relative_windings','same_windings','abs_winding'):
    for i,c in json.load(open(f'meta/{f}.json'))['collections'].items():
        P=np.array([p['p'][::-1] for p in c['points'].values()],float).reshape(-1,3); w=np.array([np.nan if p['wind_a'] is None else p['wind_a'] for p in c['points'].values()],float)
        if len(P)>1: R.append((f,i,P,w))
print('collections',len(R)); 
for H in (256,512,768,1024):
    best=[]
    for z in range(4096,17500,128):
        n=[0,0,0]
        for f,i,P,w in R: k=(P[:,0]>=z+8)&(P[:,0]<z+H-8); m=k.sum(); n[('relative_windings','same_windings','abs_winding').index(f)]+=int(m) if m>1 else 0
        best.append((n[0]+0.3*n[1],z,n))
    best.sort(reverse=True); print(H,best[:5])
z=[np.ptp(P[:,0]) for f,i,P,w in R if f=='relative_windings']; print('z span of a relative collection',np.percentile(z,[50,90,100])); d=[np.ptp(w) for f,i,P,w in R if f=='relative_windings']; print('winding span',np.percentile(d,[10,50,90,100]))
