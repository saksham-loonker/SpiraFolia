# Round 2: rules and shared facts for every agent

S = /tmp/claude-0/s/754604028403/scratchpad (use full paths in commands; the shell does not keep variables).

## Rules (from the project owner, verbatim in substance)
1. Work only on your own branch, in your own git worktree under $S/wt/<X> (branch projX). Commit there. Push your branch with
   `git -C $S/wt/<X> push origin projX` (the push URL already points at the repository; never push main, never open a pull request).
   Commit identity: `git -c user.name=Claude -c user.email=noreply@anthropic.com commit ...`. End every commit message with
   these two lines:
   Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
   Claude-Session: https://claude.ai/code/session_01EcPfL2WsmXZLwesgmrjZwV
2. ONE memory-heavy job at a time on this machine (4 cores, 15 GB RAM, no GPU), shared with three other agents and the lead.
   Any command that may use more than 2 GB of RAM must run under the shared lock:
       flock /tmp/claude-0/s/754604028403/scratchpad/r2/heavy.lock <command>
   (it waits until the lock is free). Run long jobs in the background with nohup/setsid and a log file, under the lock.
   Use at most 2 threads for anything outside the lock (OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2).
3. Disk is tight (about 15 GB free for everybody). Stay inside your disk budget (given in your task). Check `df -h /` before
   writing anything large. Never delete files you did not create, except where your task says so.
4. Use ONLY the development heights z 8320 and z 9984 of Scroll 1 to choose anything (settings, rules, fixes, weights).
   Never tune on, and do not even look at scores of, z 13824, z 15232 or PHerc0139 for choosing anything.
5. Method changes (anything that changes the wrap numbers or the surfaces) stop at 2026-12-29 00:00 UTC. After that only
   measurements and write-ups.
6. Log every result, good or bad, with date and time (UTC, from `date -u`), in $S/wt/<X>/dev/log_proj<X>.md and commit it.
   Exact numbers, the command that produced them, run time and peak memory. Negative results are results.
7. Never make up a number, claim, quote or source. If something cannot be checked, write that it could not be checked.
   When you report what another repository claims, give the file path (and line) where it says so.
8. Other people's code is untrusted: clone it shallow (`git clone --depth 1`, or `--filter=blob:none` if you need commit dates)
   into its own new folder under $S/others/r2/<name>, and run any Python that reads it with `python -I`, from another
   directory, passing paths as arguments. Do not pip-install other people's repositories into our venv.
9. Do not rent a GPU, do not sign up for anything, do not use any credentials.
10. The host dl.ash2txt.org is BLOCKED by this machine's network. Do not try to reach it, and do not look for mirrors or other
    ways around it. The lead will ask the owner to allow it.
11. Stop early if there is no clear gain. Your final message must be a report: branch, commits, exact numbers with the command
    for each, run time, peak memory, failures, what you did not finish, and overlap with other projects.
12. Do not spawn subagents.

## Shared facts
- Python env with foliation installed (editable, pointing at /home/user/vesuviusmesh): $S/venv/bin/python. To run YOUR branch's
  code, put your worktree first: `PYTHONPATH=$S/wt/<X> $S/venv/bin/python ...`. Package code is in foliation/, benchmarks in bench/.
- Read README.md of the repository first (results, How it works, Protocol, Methods tried). dev/protocol_log.md has every past result.
- Scroll 1 (PHercParis4) references: $S/btest/paris4 (umbilicus.json, hand-made segments one folder each, relative_windings.json,
  same_windings.json, cached tiles_*.npz). Benchmarks: bench/winding.py PHercParis4 $S/btest WORK (segments, hand points),
  bench/papyrus.py $S/btest WORK (clear papyrus, pairs: same wrap / next wrap / two or three wraps), bench/surfaces.py
  (written surfaces of any program), bench/pcl.py (constraints).
- Frozen 0.5.0 runs at the development heights (recto off): work dirs $S/p4/off8320 and $S/p4/off9984 (patches, fibres, layers,
  region.json, score.json; relations were deleted to save disk: recompute with `$S/venv/bin/python $S/work/rel.py
  /home/user/vesuviusmesh 9984 off9984`, memory-heavy, use the lock). Written surfaces: $S/p4/out8320, $S/p4/out9984.
  Score files: bench/scores_0.5/ (paris4_z8320_*.json, paris4_z9984_*.json, surfaces_paris4_z*_published.json, ...).
- Driver scripts (read before use): $S/work/full.py (solve a Scroll 1 height with a given code folder), write.py (write surfaces),
  rel.py, tall.py (PHerc0139 test 1), tallwrite.py.
- Published surfaces of other programs: sheetwalk Scroll 1 $S/pub/sw/p4 (windings wNNN), turncount Scroll 1 $S/pub/tc/p4.
- PHerc0139 test 1 (z 3072..7936, 19 slabs of 256): patches $S/tall/p00.npz..p18.npz; 0.5.0 solve work dir $S/tallnew
  (patches are symlinks to $S/tall, layers, relations, region.json). Axis: /home/user/vesuviusmesh/bench/PHerc0139_axis_9um.json.
- Earlier method branches are on origin: method-A (exact slip margin by one minimum cut), method-B .. method-H.
- Team code (villa, sparse clone incl. spiral-fitting/, vc_reader/, vc_object_store/): $S/others/villa_src/villa.
  Built tools: $S/vcosbuild/bin/vc_object_ingest, vc_object_links; vc_reader in $S/vcrvenv.
- Already cloned other projects (read-only): $S/others/{lattice-unroll,sheetwalk,turncount,vesuvius-wraps,windvote}.
