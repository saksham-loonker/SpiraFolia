#!/bin/bash
S=/tmp/claude-0/s/754604028403/scratchpad; export OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 PYTHONPATH=$S/wt/D; cd $S/r2/vD
date -u
$S/venv/bin/python $S/wt/D/dev/projD/drop_flagged.py $S 9984 $S/r2/vD/fix9984
$S/venv/bin/python /home/user/vesuviusmesh/bench/surfaces.py PHercParis4 $S/btest $S/p4/off9984 base=foliation:$S/p4/out9984 rays=foliation:$S/r2/vD/fix9984 --json $S/r2/vD/surf9984.json
rm -rf $S/r2/vD/fix9984; date -u
