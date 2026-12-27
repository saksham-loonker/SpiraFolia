#!/bin/bash
# pipeline2.sh 25 | 30 : finish extraction and relations for the 25- or 30-slab region; finished steps are skipped. One lock hold per 2 slabs.
S=/tmp/claude-0/s/754604028403/scratchpad; A=$S/r2/A; PY=$S/venv/bin/python; L=$S/r2/heavy.lock
cd $A
step() {
  free=$(df --output=avail -BM / | tail -1 | tr -dc 0-9)
  [ "$free" -lt 4300 ] && { echo "STOP free disk ${free}M before $*"; exit 1; }
  echo "$(date -u +%FT%TZ) run $* (free ${free}M)"
  $PY -u step.py "$@" 2>&1 | grep -v -i "warn\|semaphore" ; [ ${PIPESTATUS[0]} = 0 ] || { echo "FAILED $*"; exit 1; }
}
rel() { printf %03d $1; }
link25() { ln -sfn $A/s30/$1$(rel $2).npz $A/s25/$1$(rel $2).npz; }
have() { [ -e $A/$1/$2$(rel $3).npz ]; }
one() {
  k=$1; j=$((k-1))
  have s30 patches $k || step extract $k
  have s30 relations $j || step relate $j 30 $A/s30
  [ $j -le 23 ] && { link25 relations $j; link25 patches $j; }
  if [ $k -eq 24 ]; then link25 patches 24; have s25 relations 24 || step relate 24 25 $A/s25; fi
  [ $k -ge 20 ] && step strip $((k-2))
  return 0
}
if [ "$1" = batch ]; then shift; for k in "$@"; do one $k; done; exit 0; fi
if [ "$1" = 25 ]; then B=("21 22" "23 24"); else B=("25 26" "27 28" "29"); fi
for b in "${B[@]}"; do
  echo "$(date -u +%FT%TZ) wait for lock: slabs $b"
  flock $L ./pipeline2.sh batch $b || exit 1
done
if [ "$1" = 30 ]; then
  flock $L bash -c "[ -e $A/s30/relations029.npz ] || $PY -u step.py relate 29 30 $A/s30" || exit 1
fi
echo "$(date -u +%FT%TZ) pipeline $1 done"
