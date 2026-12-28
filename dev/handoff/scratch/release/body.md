foliation 0.5.0, the version scored in the README, and a surface set written with it.

**foliation-0.5.0-PHerc0139-z3072-7936.zip** (67 MB): one flattened tifxyz surface per turn of PHerc0139, z 3072 to 7936 of the 9.36 µm surface prediction, the whole cross-section: 120 turns, 450 pieces, 2,173 cm². With `turns.json`, the `support.tif` of every piece (0 where a hole was bridged), the spiral-fit constraints made from the surfaces (`relative_windings.json`) and a README.

Scored against 1 million points of the team's traces under the rule of `bench/surfaces.py`: 74.8% covered, 91.5% of covered points right, 99.3% at most one off. The same rule gives sheetwalk's published surfaces 67.7% and 88.8%, and turncount, run unmodified on this region, 65.8% and 61.6% (README, result 1).

All 450 surfaces load in the team's vc_reader, and vc_object_ingest takes them and the constraints with 0 problems (README, Real use).

SHA-256 of the zip: 80e20871ed66c392ba52d26b1e65e6a99e789c17b13ea06163c5cdf649d19447
