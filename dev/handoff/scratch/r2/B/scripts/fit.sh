#!/usr/bin/env bash
# fit.sh NAME STORE CONFIG_JSON_FILE : one fit on a private copy of STORE, output in runs/NAME
set -eu
B=/tmp/claude-0/s/754604028403/scratchpad/r2/B; . $B/scripts/env.sh
export OMP_NUM_THREADS=4 FIT_SPIRAL_NUM_THREADS=4 NUMBA_NUM_THREADS=4
mkdir -p $B/runs/$1; cp $B/stores/$2.vcobj $B/runs/$1/store.vcobj
export FIT_SPIRAL_CONFIG_OVERRIDES="$(cat $3)" FIT_SPIRAL_RUN_DIR=$B/runs/$1/out
date -u
cd $B/villa/spiral-fitting
$B/venv/bin/python -c 'import subprocess,sys,time,resource
t=time.time(); r=subprocess.run(sys.argv[1:]).returncode
print(f"EXIT {r} seconds {time.time()-t:.0f} peak_rss_gb {resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1e6:.2f}",flush=True)' \
  $B/venv/bin/python -u fit_spiral.py --inputs $B/data/inputs.json --object-store $B/runs/$1/store.vcobj --object-store-author projB --cache $B/data/cache
date -u
rm -f $B/runs/$1/store.vcobj*   # the private store copy, 0.65 GB
rm -f $B/runs/$1/out/checkpoint_fitted.ckpt   # 0.5 GB, not scored
