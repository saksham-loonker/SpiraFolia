#!/bin/bash
S=/tmp/claude-0/s/754604028403/scratchpad; cd /home/user/vesuviusmesh
for z in 8320 9984; do date -u; $S/venv/bin/python bench/pieces.py $S/btest $S/p4/off$z $S/p4/out$z --json $S/r2/s7/pieces_z$z.json; done; date -u
