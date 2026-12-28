#!/usr/bin/env bash
# ingest.sh DATA STORE_DIR PCL_JSON : base.vcobj (patches, fibers, shell; no hand point files) and ours.vcobj (+ our PCL)
set -euo pipefail
DATA=$1; OUT=$2; PCL=$3
S=/tmp/claude-0/s/754604028403/scratchpad; BIN=$S/vcosbuild/bin/vc_object_ingest
NS=6f1c0b9e-5a57-4f7e-9a0e-3a1d2c4b5e6f   # fixed identity namespace
ing() { $BIN --db "$OUT/base.vcobj" --author projB --derive-uuids $NS --volume-uuid s1-reference --no-progress "$@"; }
rm -f "$OUT"/base.vcobj "$OUT"/ours.vcobj
args=(); for p in "$DATA"/verified_patches/*/; do args+=(--surface "${p%/}"); done
ing --scale-factor 1 "${args[@]}"
ing --scale-factor 4 --drop-dangling-branches --fiber "$DATA/fibers_plain"
ing --scale-factor 1 --tag spiral-outer-shell --surface "$DATA/outer_shell"
cp "$OUT/base.vcobj" "$OUT/ours.vcobj"
$BIN --db "$OUT/ours.vcobj" --author projB --derive-uuids $NS --volume-uuid s1-reference --no-progress --scale-factor 1 --point-collections "$PCL"
ls -l "$OUT"
