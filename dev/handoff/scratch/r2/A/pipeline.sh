#!/bin/bash
# batch.sh-like pipeline: extract slabs 18..29, relations of 18..29 (30 slabs) and of 24 (25 slabs). One lock hold per 3 slabs.
S=/tmp/claude-0/s/754604028403/scratchpad; A=$S/r2/A; PY=$S/venv/bin/python; L=$S/r2/heavy.lock
cd $A
step() {
  free=$(df --output=avail -BM / | tail -1 | tr -dc 0-9)
  [ "$free" -lt 4600 ] && { echo "STOP free disk ${free}M before $*"; exit 1; }
  echo "$(date -u +%FT%TZ) run $* (free ${free}M)"
  $PY -u step.py "$@" || { echo "FAILED $*"; exit 1; }
}
rel() { printf %03d $1; }
one() {
  k=$1; j=$((k-1))
  step extract $k
  if [ $j -ge 18 ]; then
    step relate $j 30 $A/s30
    [ $j -le 23 ] && { ln -sfn $A/s30/relations$(rel $j).npz $A/s25/relations$(rel $j).npz; ln -sfn $A/s30/patches$(rel $j).npz $A/s25/patches$(rel $j).npz; }
  fi
  if [ $k -eq 25 ]; then ln -sfn $A/s30/patches024.npz $A/s25/patches024.npz; step relate 24 25 $A/s25; fi
  [ $k -ge 20 ] && step strip $((k-2))
  return 0
}
if [ "$1" = batch ]; then
  shift; for k in "$@"; do one $k; done; exit 0
fi
$PY -c "
from common import *
setup(A+'/s30',30,18); setup(A+'/s25',25,18)"
for b in "18 19 20" "21 22 23" "24 25 26" "27 28 29"; do
  echo "$(date -u +%FT%TZ) wait for lock: slabs $b"
  flock $L ./pipeline.sh batch $b || exit 1
done
flock $L bash -c "$PY -u step.py relate 29 30 $A/s30 && $PY -u step.py strip 28 && $PY -u step.py strip 29" || exit 1
ln -sfn $A/s30/patches018.npz $A/s25/patches018.npz
echo "$(date -u +%FT%TZ) pipeline done"
