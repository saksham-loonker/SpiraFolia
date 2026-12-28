#!/usr/bin/env bash
# score.sh OUT.json NAME... : the pre-registered scoring of the named runs (unspliced, then spliced)
S=/tmp/claude-0/s/754604028403/scratchpad; B=$S/r2/B; out=$1; shift
args=(); for n in "$@"; do args+=($n=$(echo $B/runs/$n/out/meshes/fitted*)); done
export PYTHONPATH=$S/wt/B OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 NUMBA_NUM_THREADS=2
run() { $S/venv/bin/python -c 'import subprocess,sys,time,resource
t=time.time(); r=subprocess.run(sys.argv[1:]).returncode
print(f"EXIT {r} seconds {time.time()-t:.0f} peak_rss_gb {resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1e6:.2f}",flush=True)' \
  $S/venv/bin/python $S/wt/B/bench/spiralfit.py $S/btest/paris4 8704 9088 "${args[@]}" --patches $B/data/verified_patches "$@"; }
run --out $B/$out.json
run --spliced --out $B/$out-spliced.json
