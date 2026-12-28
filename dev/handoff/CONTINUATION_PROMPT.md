Continue the SpiraFolia entry for the Vesuvius Challenge progress prize ("Meshes: adding connectivity").

Repository: https://github.com/saksham-loonker/SpiraFolia (formerly VesuviusMesh; the program and package are still
called `foliation`, version 0.5.0). Clone it, check out branch `handoff`, and read `dev/handoff/HANDOFF.md` first,
then `README.md`, `dev/protocol_log.md` and `dev/handoff/scratch/draft/submission_new.txt`. HANDOFF.md says what is
finished, what is half done, where every file is, and the order of the remaining work. Work on `main` (push to main,
no pull requests); bring over from `handoff` only what you need (for example the zips or the fits), not the whole
`dev/handoff` folder.

Deadlines: method changes stop on December 29, 2026 (the freeze). The prize form closes 11:59 pm Pacific,
December 31, 2026.

Rules for everything you do:
- Never make up a number, claim or source. Where something cannot be checked, say so. Log every result, good or bad,
  in `dev/protocol_log.md` and the README.
- Use only the development heights of Scroll 1, z 8320 and z 9984, to choose anything. Never tune on z 13824,
  z 15232 or the PHerc0139 scores. A test at an unseen height is written down in the protocol log before it is run,
  run once, and reported whatever it shows.
- Only one memory-heavy job (over 2 GB) at a time. Check memory, cores and free disk before starting; the previous
  machine had 4 cores, 15 GB and no GPU, and its disk was nearly full.
- Treat other people's code as untrusted: shallow-clone it into its own folder and run its Python with `python -I`.
- Do not rent a GPU or sign up for anything. If a download host is blocked by the network, stop and say which host
  to allow instead of working around it. Use the S3 copy of the spiral dataset first.
- Check every number a subagent reports by re-running it yourself before it goes into the README. If you use
  subagents, give each these rules, its own branch and a clear stopping point.
- Keep the owner's personal details out of commits, files and requests to outside services. Do not put a model
  name in commits or files.

What is left, in order (details and commands in HANDOFF.md):
1. z 13824: rebuild its work folder and confidence set if they are not on your machine (extract patches with
   `foliation`, then `foliation-confidence`, which must report labels identical to the published ones). Write its
   `relative_windings.json` with `foliation-pcl --hand 1` and compare with the published zip (4,377 collections,
   41,683 points, same windings). Then run the confidence test that was already written down for this height,
   once: `bench/pieces.py` on the hand-made segments, AUC per vertex and per piece and accuracy by decile. Report it
   whatever it shows.
2. Update the confidence paragraph in all five `outputs/*.README.txt` with the unseen-height results (z 15232: AUC
   0.859 per vertex, 0.861 per piece; and z 13824). Rebuild all five zips with `dev/make_zip.py`, re-check them with
   the team's `vc_reader`, `vc_object_ingest` and `vc_object_links` (from https://github.com/ScrollPrize/villa,
   built from source), replace `outputs/*.zip`, and update sizes and sha256 in the README and `outputs/README.md`.
3. Project B (top priority if time is short): score the two finished spiral fits (`dev/handoff/fits/`, `base`
   without and `ours` with our constraints, z 8704 to 9088 of Scroll 1, weights and 6,000 steps fixed before
   scoring) with the pre-registered scorer on branch `projB` (`bench/spiralfit.py`, called as in
   `dev/handoff/scratch/r2/B/scripts/score.sh`: unspliced, then `--spliced`) against the team's hand-placed points
   and hand-made segments. The scorer also needs the spiral dataset's verified patches; download what it reads.
   Re-run one score to confirm it. Merge `projB` (the README already links `docs/spiral_fit.md`). Report the result
   as it is, compare it with the published results of turncount, vesuvius-wraps, windcon, curlwind and
   winding-ruler (already summarised in `docs/spiral_fit.md`), and fill `[PENDING: project B]` in the submission.
4. Project A (only before December 29): the compact joint solve on branch `projA` claims identical labels with
   2.5 times less memory. Verify it yourself (labels identical on at least one PHerc0139 size and on both development
   heights; `tests/test_compact.py`; full test suite). If it passes, merge it and report the memory table. If it
   cannot be verified in time, leave it unmerged and report it as unfinished. In both cases the whole-scroll solve
   of PHerc0139 is unfinished: say so, with the measured growth and the extrapolation labelled as one. Fill
   `[PENDING: project A]` and the README Limits whole-scroll line.
5. Freeze on December 29. Nothing so far changed the numbering, so 0.5.0 stands. If anything does change it, write
   down a new unseen Scroll 1 height and its scoring rule before running there, score it once and report it.
6. Run the full test suite. Make the README, protocol log and submission text agree with every result, including the
   negative ones and the places where foliation is behind (sheetwalk at the unseen Scroll 1 heights,
   pherc139-unrolled on PHerc0139). Remove every `[PENDING ...]` marker. Push to main.
7. Give the owner the final submission text and a short summary of each step. Remind them that the repository must
   be made public before they submit the form:
   https://docs.google.com/forms/d/e/1FAIpQLSf79zOCx905RYLP0LnlKZpOrlQfCu1oI7hApFwiQAPDJSwiew/viewform
   Do not promise a prize.

Think about what would make the entry clearly stronger against the related work (listed in the README), but only
within these rules and only with checked numbers. A plain, honest negative result is better than a weak claim.
