exec(open('/tmp/claude-0/s/754604028403/scratchpad/r2/B/s3ls.py').read())
for p in ['winding_inference/','lasagna_inputs/las_008_grad_mag.ome.zarr.respool_g4/','lasagna_inputs/las_008_nx.ome.zarr.respool_g4_pair/']:
    k,_,_=ls(D+p)
    print(p,len(k),sum(s for _,s in k))
    for x,s in k: 
        if len(k)<60: print('   ',s,x[len(D+p):])
k,_,_=ls(D+'verified_patches/')
json.dump([(x[len(D):],s) for x,s in k],open('vp_keys.json','w'))
per=collections.Counter()
for x,s in k: per[x[len(D):].split('/')[1]]+=s
print('verified_patches files',len(k),'patches',len(per),'bytes',sum(s for _,s in k))
print(collections.Counter(x.rsplit('/',1)[1] for x,_ in k).most_common(8))
