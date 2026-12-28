set -x
S=/tmp/claude-0/s/754604028403/scratchpad
export OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 PYTHONPATH=$S/wt/D
cd $S/projD
for z in 8320 9984; do
  $S/venv/bin/python $S/wt/D/dev/projD/drop_flagged.py $S $z $S/projD/fix$z
  $S/venv/bin/python $S/wt/D/bench/surfaces.py PHercParis4 $S/btest $S/p4/off$z base=foliation:$S/p4/out$z rays=foliation:$S/projD/fix$z --json $S/projD/surf$z.json
done
$S/venv/bin/python variants.py $S
