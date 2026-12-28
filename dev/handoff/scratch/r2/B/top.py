exec(open('/tmp/claude-0/s/754604028403/scratchpad/r2/B/s3ls.py').read())
k,p,_=ls(D,'/')
for x,s in k: print(s, x[len(D):])
for x in p: print('DIR', x[len(D):])
for x in p:
    a,b,_=ls(x,'/',2)
    print('==',x[len(D):],'files(first pages):',len(a),sum(s for _,s in a),'subdirs:',len(b),_ )
    for y,s in a[:8]: print('    ',s,y[len(D):])
    for y in b[:6]: print('     DIR',y[len(D):])
