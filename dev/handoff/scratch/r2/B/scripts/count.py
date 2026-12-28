import json, numpy as np, sys
F='/tmp/claude-0/s/754604028403/scratchpad/btest/paris4/'
for name in ('relative_windings','same_windings'):
    cs=json.load(open(F+name+'.json'))['collections'].values()
    for a in [8320,8448,8576,8704,9984,10112,10240,10368]:
      for h in (384,):
        steps=cl=0
        for c in cs:
            z=np.array([c['points'][k]['p'][2] for k in sorted(c['points'],key=int)])
            n=((z>=a)&(z<a+h)).sum()
            if n>1: steps+=n-1; cl+=1
        print(name,a,a+h,'collections',cl,'steps',steps)
