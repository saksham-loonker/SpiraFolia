# Project C log (related work and ink)

## 2026-12-27 11:16 UTC part 1, related work
- Cloned 14 repositories with --filter=blob:none into scratchpad/others/r2 (sparse checkout without binaries). No code of theirs was run.
- Wrote docs/related_work.md (methods, headline numbers with file:line, overlap table, README and submission claims that must change).
- Found: the FIT_NOTES.md of the team's generation 19 fit (open-data bucket) lists abs_winding.json, relative_windings.json and verified patches as inputs, and its checkpoint manifest same_windings.json. These are the hand-placed points the README scores it on (revision dated after the fit, so identity of the files cannot be checked).
- Found: turncount does not run its cuts to the end (docs/method.md:58), so the README sentence "turncount and windvote also solve exactly" is wrong for turncount.
- Found: README "built for CUDA" as the reason for not running the fit is weakened by turncount and sheetwalk, which ran reduced fits on CPUs.

## 2026-12-27 11:57 UTC part 2, ink on the unseen-height surfaces
- Sampled the published fullsup 3D ink prediction (level 2, 9.6 um) on the 0.5.0 surfaces, max over +-8 voxels: bench/ink_render.py. No detector run, nothing chosen from the pictures.
- Commands: python bench/ink_render.py p4/out13824 ink_C/13824 w030_0 (46 s, peak 1905 MB); w020_0 w040_0 w050_0 w060_0 w070_0 w080_0 w094_0 w110_0 w125_0 w136_0 w138_0 w140_0 (1120 s, peak 2479 MB, OMP and NUMBA threads 2); p4/out15232 ... w030_0 (rendered in a run that was then stopped), w060_0 w094_0 w136_0 w138_0 w140_0 (322 s, peak 1948 MB).
- Rule slip: the 1120 s run peaked at 2479 MB outside the shared lock (the lock was held by another job; I had expected under 2 GB). The chunk cache was then lowered to 16 chunks.
- Result: letter-like shapes, clearly Greek capitals, on turns 20, 30, 40 (z 13824) and 30 (z 15232); unsure on turns 50 to 125; no legible letters on turns 136, 138, 140 at either height. No reading claimed. Pictures in docs/ink/, full size in scratchpad/ink_C. Details in docs/ink.md.
