#!/bin/bash
# confidence for the downloads; no wrap number changes (checked by the program)
S=/tmp/claude-0/s/754604028403/scratchpad; cd /home/user/vesuviusmesh
run() { OMP_NUM_THREADS=3 $S/venv/bin/python -c "
import resource,sys; from foliation import confidence
try: confidence.main(sys.argv[1:])
finally: print('peak %.1f GB'%(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6), flush=True)" "$@"; }
for p in 13824:off13824:out13824 15232:frz15232:out15232; do
  IFS=: read z w o <<< "$p"; date -u; echo "== $z"
  rm -rf $S/r2/dl/p4_$z; cp -r $S/p4/$o $S/r2/dl/p4_$z
  run $S/p4/$w $S/r2/dl/p4_$z --umbilicus $S/btest/paris4/umbilicus.json --workers 3
  [ $z = 15232 ] && rm -f $S/p4/frz15232/relations*.npz
done
date -u; echo "== 0139"
rm -rf $S/r2/dl/0139; cp -r $S/tall05 $S/r2/dl/0139
run $S/tallnew $S/r2/dl/0139 --umbilicus /home/user/vesuviusmesh/bench/PHerc0139_axis_9um.json --workers 2
date -u
