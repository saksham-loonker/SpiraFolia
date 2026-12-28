#!/bin/bash
S=/tmp/claude-0/s/754604028403/scratchpad; cd /home/user/vesuviusmesh
run() { OMP_NUM_THREADS=3 $S/venv/bin/python -c "
import resource,sys; from foliation import confidence
try: confidence.main(sys.argv[1:])
finally: print('peak %.1f GB'%(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6), flush=True)" "$@"; }
date -u; rm -rf $S/r2/s7/conf8320; cp -r $S/p4/out8320 $S/r2/s7/conf8320
run $S/p4/off8320 $S/r2/s7/conf8320 --umbilicus $S/btest/paris4/umbilicus.json --workers 3
$S/venv/bin/python bench/pieces.py $S/btest $S/p4/off8320 $S/r2/s7/conf8320 --json $S/r2/s7/conf_pieces_z8320.json
date -u
run $S/p4/off9984 $S/r2/s7/conf9984 --umbilicus $S/btest/paris4/umbilicus.json --workers 3 --sizes-only
date -u
