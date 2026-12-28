#!/usr/bin/env bash
# the pre-registered fits, one at a time, each taking the shared lock for itself; stops if free disk is under 5 GB
B=/tmp/claude-0/s/754604028403/scratchpad/r2/B
for spec in base:base ours:ours ours_gen19:ours base_s2:base ours_s2:ours; do
  n=${spec%:*}; s=${spec#*:}
  grep -q "^EXIT 0 " $B/logs/$n.log 2>/dev/null && continue
  [ "$(df --output=avail -k / | tail -1)" -lt 5000000 ] && { echo "low disk before $n"; break; }
  flock $B/../heavy.lock bash $B/scripts/fit.sh $n $s $B/runs/$n.json > $B/logs/$n.log 2>&1
  grep "^EXIT" $B/logs/$n.log
done
