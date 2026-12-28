#!/bin/bash
S=/tmp/claude-0/s/754604028403/scratchpad; cd /home/user/vesuviusmesh
date -u; echo "== pcl"
$S/venv/bin/python -m foliation.pcl $S/r2/dl/p4_13824 $S/r2/dl/pcl_13824 --umbilicus $S/btest/paris4/umbilicus.json --hand 1 2>&1 | tail -4
date -u; echo "== unseen confidence test z 13824"
$S/venv/bin/python bench/pieces.py $S/btest $S/p4/re13824 $S/r2/dl/p4_13824 --json $S/r2/unseen/pieces_z13824.json > $S/r2/unseen/z13824.log 2>&1; tail -40 $S/r2/unseen/z13824.log
date -u
