#!/bin/bash
S=/tmp/claude-0/s/754604028403/scratchpad; cd /home/user/vesuviusmesh
for z in 8320 9984; do
 date -u; $S/venv/bin/python -c "
import resource,runpy,sys; sys.argv=sys.argv[1:]; sys.path.insert(0,'bench')
try: runpy.run_path(sys.argv[0],run_name='__main__')
finally: print('peak %.1f GB'%(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6))" bench/surfaces.py PHercParis4 $S/btest $S/p4/off$z all=foliation:$S/p4/out$z largest=foliation:$S/r2/s7/big$z --json $S/r2/s7/largest_z$z.json
done; date -u
