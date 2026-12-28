## Towards the whole scroll: what the joint solve costs

All slabs of a region are one minimum-cut problem. The solver now stores it compactly (node numbers int32, offsets int16,
slopes int32, int64 where a value does not fit) and builds arcs only for the relations that are at their kink. The energy, the
start and the moves are unchanged, so the labels are too: on PHerc0139 every array of every layers file is identical to 0.5.0's.

PHerc0139, the y/x box of test 1, joint solve alone in its own process (4 cores, 15 GB, peak resident memory):

| slabs of 256 slices | groups of patches | relations | 0.5.0 | compact | layers |
|---|---|---|---|---|---|
| 19 (z 3072 to 7936, test 1) | 2,384,931 | 14,901,213 | 5.37 GB, 828 s | 2.06 GB, 559 s | identical |
| 25 (z 3072 to 9472) | 4,619,540 | 28,388,163 | 9.35 GB, 2473 s | 3.83 GB, 1985 s | identical |
| 30 (z 3072 to 10752) | 5,778,228 | 35,583,431 | 11.69 GB, 2757 s | 4.63 GB, 2277 s | identical |

Memory follows the number of relations, not the number of slabs: about 0.13 GB per million (0.5.0: 0.30). Slabs differ widely;
the three
slabs looked at alone between z 7936 and 9216 give two to six times the relations of three slabs lower down.

Two things said earlier here were wrong. The 7.7 GB of test 1 was the memory of computing relations, not of the joint solve.
And the box of test 1 is not the whole cross-section: it holds 74% of the papyrus at those heights.

**The whole scroll has not been solved.** It is about 82 slabs. Extrapolated, not measured: the same box over the whole height
would take 8 to 20 GB with the compact solver, the whole cross-section 11 to 29 GB, depending on how disordered the slabs not yet
computed are. It would also need about 75 GB of disk for working files.
