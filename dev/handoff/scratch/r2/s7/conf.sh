#!/bin/bash
S=/tmp/claude-0/s/754604028403/scratchpad; cd /home/user/vesuviusmesh
for z in 9984 8320; do
 date -u; rm -rf $S/r2/s7/conf$z; cp -r $S/p4/out$z $S/r2/s7/conf$z
 OMP_NUM_THREADS=3 $S/venv/bin/python -c "
import resource,sys; from foliation import confidence
try: confidence.main(sys.argv[1:])
finally: print('peak %.1f GB'%(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6), flush=True)" $S/p4/off$z $S/r2/s7/conf$z --umbilicus $S/btest/paris4/umbilicus.json --workers 3
 $S/venv/bin/python bench/pieces.py $S/btest $S/p4/off$z $S/r2/s7/conf$z --json $S/r2/s7/conf_pieces_z$z.json
done; date -u
