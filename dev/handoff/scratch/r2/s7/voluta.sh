#!/bin/bash
S=/tmp/claude-0/s/754604028403/scratchpad; cd /home/user/vesuviusmesh; date -u
OMP_NUM_THREADS=3 $S/venv/bin/python -c "
import resource,runpy,sys; sys.argv=sys.argv[1:]; sys.path.insert(0,'bench')
try: runpy.run_path(sys.argv[0],run_name='__main__')
finally: print('peak %.1f GB'%(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6))" bench/surfaces.py PHerc0139 $S/btest $S/tallnew foliation=foliation:$S/tall05 voluta=voluta:$S/others/r2data/p139u/turns --json $S/r2/s7/surfaces_PHerc0139_voluta.json
date -u
