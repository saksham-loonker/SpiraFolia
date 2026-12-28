#!/bin/bash
# part.sh 25 | 30 : extraction and relations, frozen solve, compact solve, comparison. Run the whole of it under the shared lock.
S=/tmp/claude-0/s/754604028403/scratchpad; A=$S/r2/A; PY=$S/venv/bin/python; n=$1
cd $A
need() { free=$(df --output=avail -BM / | tail -1 | tr -dc 0-9); [ "$free" -lt $1 ] && { echo "STOP free disk ${free}M, need $1"; exit 1; }; echo "$(date -u +%FT%TZ) free ${free}M"; }
if [ $n = 25 ]; then ./pipeline2.sh batch 21 22 23 24 || exit 1
else ./pipeline2.sh batch 25 26 27 28 29 || exit 1; [ -e s30/relations029.npz ] || $PY -u step.py relate 29 30 $A/s30 || exit 1; fi
mkdir -p s${n}new
for k in $(seq 0 $((n-1))); do for f in patches relations; do q=$f$(printf %03d $k).npz; ln -sfn $(realpath s$n/$q) s${n}new/$q; done; done
for v in frozen new; do
  need 4600
  if [ $v = frozen ]; then d=s$n; code=/home/user/vesuviusmesh; else d=s${n}new; code=$S/wt/A; fi
  echo "$(date -u +%FT%TZ) solve $v $n"
  CODE=$code $PY -u solve.py $A/$d $n > solve${n}_$v.log 2>&1 || { echo "FAILED solve $v $n"; exit 1; }
  tail -1 solve${n}_$v.log
  $PY hash.py $d $n > hash${n}_$v.txt && rm $d/layers*.npz
done
cmp -s hash${n}_frozen.txt hash${n}_new.txt && echo "IDENTICAL $n: $(wc -l < hash${n}_new.txt) arrays" || { echo "DIFFERENT $n"; diff hash${n}_frozen.txt hash${n}_new.txt | head; }
echo "$(date -u +%FT%TZ) part $n done"
