# SpiraFolia: handoff at the stop (2026-12-28, about 06:30 UTC)

All work was stopped on the owner's request: both subagents (projects A and B), their queued jobs and the lead's own
z 13824 job. Nothing is running. This file says what is finished, what is half done, where every piece is, and what
is left. The continuation prompt is `CONTINUATION_PROMPT.md` next to it.

Repository: https://github.com/saksham-loonker/SpiraFolia (private until the owner makes it public; the old
VesuviusMesh URL redirects). The program and Python package are still called `foliation`, version 0.5.0.

## What is in this export (branch `handoff`)

| path | what |
|---|---|
| `dev/handoff/HANDOFF.md` | this file |
| `dev/handoff/CONTINUATION_PROMPT.md` | the prompt for the next agent |
| `dev/handoff/scratch/` | 705 files (13 MB): every script, log, small result and the submission draft from the scratchpad, at their scratchpad paths. Data, virtual environments and other people's code were left out (see below) |
| `dev/handoff/scratch/draft/submission_new.txt` | the submission text, with `[PENDING ...]` markers |
| `dev/handoff/zips/` | the four rebuilt downloads with `confidence.tif` (not yet in `outputs/`; see "Downloads") |
| `dev/handoff/fits/projB_fits_base_ours.tar.gz` | project B's two finished spiral fits (`base/out`, `ours/out` and their configs), 4.5 CPU hours, not yet scored |
| `dev/handoff/MANIFEST_scratchpad.tsv` | size and file count of every scratchpad folder to depth 2 (54 GB in all) |
| `dev/handoff/SHA256SUMS.txt` | checksums of everything above |

Not exported, because of size or because it is other people's code: the work folders of the solves (`p4/`, `tall*/`,
about 33 GB, rebuildable with `foliation` from the public prediction), the spiral-fit inputs and stores of project B
(`r2/B/data`, `r2/B/stores`, 2.6 GB, downloaded from the public spiral dataset), the partial fits `ours_gen19` and
`base_s2` (killed, worthless), virtual environments, the built team tools (`vcosbuild`, `sf_build`), and the shallow
clones of the other repositories (`others/`, `ext/`, `pub/`, `r2/B/villa`). The scratchpad is on an ephemeral cloud
container; if the next agent runs elsewhere, none of it is there and it must be rebuilt from the steps below.

The session transcript was not exported: it holds the owner's private account details.

## Branches on GitHub

| branch | state |
|---|---|
| `main` (4faf933) | the submission: README with results 1 to 7, protocol log, outputs (old zips, without confidence), docs, tests |
| `handoff` | main + this export |
| `projA` (66571eb) | **not merged.** Compact joint solve (int32/int16 relations, arcs only at the kink), `foliation/solve.py`, `mincut.py`, `scroll.py`, `tests/test_compact.py`, write-up `dev/readme_projA.md`, log `dev/log_projA.md`. Agent's claim: identical layers on PHerc0139 at 19, 25 and 30 slabs, memory 2.06 / 3.83 / 4.63 GB against 5.37 / 9.35 / 11.69 GB for 0.5.0. **Not re-run by the lead.** The identity check on the Scroll 1 development heights (`dev/projA/dev.sh`) never started (it was waiting for the lock when stopped) |
| `projB` (f046871) | **not merged.** `bench/spiralfit.py` (scorer), `tests/test_spiralfit.py`, `docs/spiral_fit.md` (GPU steps and others' published results; the README already links to it, so the link is broken on main until it is merged), log `dev/log_projB.md`. Fits `base` and `ours` finished (seed 1, z 8704 to 9088, 6,000 steps, CPU); **neither is scored** |
| `projC`, `projD` | content already on main (related work, ink, project D) |
| `method-A` ... `method-H`, `dev/baseline-0.5` | earlier rounds, kept for the record |

## The nine steps: where each stands

1. **Pull and clean install**: done (protocol log: fresh folder and venv, Python 3.13, `pip check` clean, 105 tests passed; `bench/bench.py --help` fixed). Python 3.10 to 3.12 not tested.
2. **Related work**: done. 15 repositories read, credited in README "Related work" and `docs/related_work.md`, novelty claims changed, VesuviusMesh links fixed in README.txt files, zips and submission.
3. **Project B, our constraints in the team's spiral fit**: the fit runs on this CPU over z 8704 to 9088 of Scroll 1. Weights and N = 6000 steps were fixed before scoring (`dev/log_projB.md` on `projB`). `base` (no file of ours) and `ours` (with our `relative_windings.json`) finished; `ours_gen19`, `base_s2`, `ours_s2` did not. **To do:** score with the pre-registered `scripts/score.sh scores1 base ours` (in `scratch/r2/B/scripts/`; it calls `bench/spiralfit.py` from projB on the hand-placed points and hand-made segments, unspliced then spliced), re-run one score yourself, merge projB, fill `[PENDING: project B]` in the submission and the README. The GPU steps for a full run are already written in `docs/spiral_fit.md`.
4. **Project A, whole-scroll solve of PHerc0139**: memory measured at 19, 25, 30 slabs (table above). Whole scroll (about 82 slabs) **not solved**; extrapolation 8 to 29 GB, and about 75 GB of disk. The compact solver is a method change: it must be verified (labels identical, at least one PHerc0139 size and both development heights) and merged before the freeze on **December 29**, or reported as unfinished. If merged, the numbering does not change (same labels), so 0.5.0 stands.
5. **Project D**: done and merged (README result 7). Sheetwalk is not ahead at the development heights; the ray-order fix was rejected; re-run by the lead.
6. **Project C, ink**: done (`docs/ink.md`): the team's published 3D ink prediction sampled on our unseen-height surfaces on a CPU; letter-like shapes by eye on inner turns 20 to 40, none legible on the outer turns 136 to 140; no reading proposed.
7. **Smaller pieces and confidence**: done. Smaller pieces are marked `unverified` in `turns.json`. Confidence = slip margin per ridge point of the set the cut moves (`foliation-confidence`, `confidence.tif`, `turns.json`, weights in `relative_windings.json`), chosen at the development heights (AUC 0.73 / 0.67 per vertex), then tested once at the pre-declared unseen height z 15232: **AUC 0.859 per vertex, 0.861 per piece**; weakest tenth right at 78.1% against 95.1%. Logged in README result 6 and `dev/protocol_log.md`.
8. **Freeze**: method changes stop December 29. Nothing so far changed the numbering, so no new unseen height is needed; keep 0.5.0.
9. **Finish**: partly done (see "Downloads" and "Left to do").

## Downloads (step 9)

Confidence runs re-solve each region and check that the labels are identical to the published ones; all five did.

| download | confidence run | labels | zip with confidence | team tools re-check |
|---|---|---|---|---|
| z 8320 | converted from the stored development run | identical | `zips/`, 25,170,417 B | vc_reader 370 surfaces, 0 different; ingest 0 problems; 39,795 points linked |
| z 9984 | converted | identical | `zips/`, 26,834,628 B | 352, 0 different; 0 problems; 36,320 linked |
| z 15232 | 37 min, 6.1 GB | identical | `zips/`, 23,202,055 B | 339, 0 different; 0 problems; 38,544 linked |
| PHerc0139 | 3 h 13 min, 5.1 GB | identical | `zips/`, 67,253,356 B | 450, 0 different; 0 problems; 165,253 linked |
| z 13824 | 34 min, 3.1 GB, done 05:41 UTC | identical (log in `scratch/r2/dl/re13824.log`) | **not built** | **not done** |

z 13824's patch files had been deleted in an earlier cleanup; they were re-extracted into `$S/p4/re13824` and the
confidence written into `$S/r2/dl/p4_13824` (a copy of `p4/out13824`). Median piece margin 60,169, 0 for 11 of 337
pieces; 1,085 parts, median 39.68. These folders are only on the old container.

The zips in `zips/` hold README.txt files that still say confidence was "Not tested at any other height". They must be
rebuilt after that paragraph is updated (below), so treat them as a check that the build works, not as final.

## Left to do, in order

1. z 13824: `python -m foliation.pcl P4_13824 PCL_13824 --umbilicus UMBILICUS --hand 1`; compare with the
   published zip's `relative_windings.json` (expect 4,377 collections, 41,683 points, identical windings, confidence
   added); then the **pre-declared** unseen confidence test, once, reported whatever it shows:
   `python bench/pieces.py BTEST WORK P4_13824 --json bench/pieces_z13824.json` (the z 15232 call was
   `bench/pieces.py $S/btest $S/p4/frz15232 $S/r2/dl/p4_15232 --json ...`). Log it in `dev/protocol_log.md`, README
   result 6, the Limits confidence line and the submission (`[PENDING z 13824]`).
2. Update the confidence paragraph of all five `outputs/*.README.txt` with the unseen results; rebuild all five zips
   with `dev/make_zip.py NAME SURFACES RELATIVE_WINDINGS README_TXT OUT_DIR`; re-check with vc_reader,
   vc_object_ingest and vc_object_links (`scratch/r2/vc/ingest.sh`, `ingest139.sh`); replace `outputs/*.zip`; update
   sizes and sha256 in the README Downloads table and `outputs/README.md`.
3. Project B: score, verify, merge, write up (step 3 above).
4. Project A: verify, merge or report unfinished, before December 29 (step 4 above).
5. Full test suite (`python -m pytest -q`), final README, protocol log and submission text; push main.
6. The owner must make the repository public and submit the form before 11:59 pm Pacific, December 31, 2026:
   https://docs.google.com/forms/d/e/1FAIpQLSf79zOCx905RYLP0LnlKZpOrlQfCu1oI7hApFwiQAPDJSwiew/viewform

## Paths on the old container (for reading the scratch copies)

`$S` = `/tmp/claude-0/s/754604028403/scratchpad`; `$S/venv` the environment with foliation installed;
`$S/btest/paris4` the Scroll 1 references (hand-placed points, hand-made segments, `umbilicus.json`);
`$S/p4/off8320`, `off9984` the development-height work folders; `$S/p4/frz15232`, `re13824` the unseen ones;
`$S/p4/out*` the written surfaces; `$S/r2/dl/*` the confidence sets and `pcl_*` the new relative_windings;
`$S/r2/vc` the team-tool checks; `$S/r2/A` project A's runs; `$S/r2/B` project B's fit (venv, villa clone, data,
stores, runs, scripts); `$S/draft` the submission draft. Heavy jobs took a shared lock:
`flock $S/r2/heavy.lock CMD` (one job over 2 GB at a time; 4 cores, 15 GB, no GPU).
