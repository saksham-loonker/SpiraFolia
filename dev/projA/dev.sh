#!/bin/bash
# identity check of the compact solve on the two development heights of Scroll 1 (with fibres). Run under the shared lock.
S=/tmp/claude-0/s/754604028403/scratchpad; A=$S/r2/A; PY=$S/venv/bin/python; cd $A
for z in 9984 8320; do
  free=$(df --output=avail -BM / | tail -1 | tr -dc 0-9); [ "$free" -lt 6000 ] && { echo "STOP free ${free}M"; exit 1; }
  echo "$(date -u +%FT%TZ) z $z free ${free}M"
  $PY -u dev_height.py rel $z || exit 1
  CODE=$S/wt/A $PY -u dev_height.py solve $z || exit 1
  $PY compare.py $S/p4/off$z $A/d$z 3
  rm -f d$z/relations*.npz d$z/layers*.npz
done
echo "$(date -u +%FT%TZ) dev done"
