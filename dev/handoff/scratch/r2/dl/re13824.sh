#!/bin/bash
# z 13824: the patches of off13824 were links to a deleted folder; extract them again, then confidence
S=/tmp/claude-0/s/754604028403/scratchpad; cd /home/user/vesuviusmesh; W=$S/p4/re13824
date -u; echo "== extract"
OMP_NUM_THREADS=1 $S/venv/bin/python -c "
import json,resource
from foliation.scroll import Scroll
from foliation import io
r=json.load(open('$W/region.json'))
s=Scroll(r['path'],r['origin'],r['shape'],io.load_umbilicus('$S/btest/paris4/umbilicus.json',1.0),'$W',level=r['level'],hand=r['hand'],slab=r['slab'],workers=3)
s.extract()
print('peak main %.1f GB'%(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6))
" || exit 1
date -u; echo "== 13824"
rm -rf $S/r2/dl/p4_13824; cp -r $S/p4/out13824 $S/r2/dl/p4_13824
OMP_NUM_THREADS=3 $S/venv/bin/python -c "
import resource,sys; from foliation import confidence
try: confidence.main(sys.argv[1:])
finally: print('peak %.1f GB'%(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6), flush=True)" $W $S/r2/dl/p4_13824 --umbilicus $S/btest/paris4/umbilicus.json --workers 3
date -u
