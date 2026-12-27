# Project C log (related work and ink)

## 2026-12-27 11:16 UTC part 1, related work
- Cloned 14 repositories with --filter=blob:none into scratchpad/others/r2 (sparse checkout without binaries). No code of theirs was run.
- Wrote docs/related_work.md (methods, headline numbers with file:line, overlap table, README and submission claims that must change).
- Found: the FIT_NOTES.md of the team's generation 19 fit (open-data bucket) lists abs_winding.json, relative_windings.json and verified patches as inputs, and its checkpoint manifest same_windings.json. These are the hand-placed points the README scores it on (revision dated after the fit, so identity of the files cannot be checked).
- Found: turncount does not run its cuts to the end (docs/method.md:58), so the README sentence "turncount and windvote also solve exactly" is wrong for turncount.
- Found: README "built for CUDA" as the reason for not running the fit is weakened by turncount and sheetwalk, which ran reduced fits on CPUs.
