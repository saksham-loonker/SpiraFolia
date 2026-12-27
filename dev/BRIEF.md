# Scroll 1 experiment protocol

The method branches compare changes to the common `dev/baseline-0.5` implementation. The scoring driver is [run.py](run.py). The [results table](../README.md#methods-tried-for-this-version-and-dropped) summarises the experiments.

## Evaluation regions

Development used PHercParis4 at z 8320–9088 and 9984–10752. The regions starting at z 13824 and 15232 were held out. Reference segments, points and the team’s fit are for scoring only.

## Comparison procedure

1. Run the baseline and the variant with the same scoring code and input regions. Keep experimental features disabled by default.
2. Start with one slab at each development height. The screening criterion at z 9984 is a gain of at least 0.5 percentage points in exact papyrus agreement with no decline on same-wrap pairs 300–1000 voxels apart. At z 8320 neither metric should fall by more than 0.3 points.
3. For qualifying variants, compare three slabs at both heights. Run memory-intensive jobs separately.
4. Record the variant count, measured scores, runtime, peak memory and any failed or skipped runs. Distinguish diagnostics that estimate confidence from changes to the wrap numbers themselves.
