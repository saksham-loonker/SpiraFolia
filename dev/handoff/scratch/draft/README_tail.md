## Related work, and what is new here

Integer wrap numbers from exact minimum cuts, and one tifxyz per wrap, are **not** new here. Others did this before or at the same time, and some of them more broadly:

- [lattice-unroll](https://github.com/mrwatts88/lattice-unroll) (Matt Watts, November 2026) came first: exact integer windings by repeated minimum cuts on the published spiral tracks, one tifxyz per winding.
- [turncount](https://github.com/YKZidan/turncount) (YKZidan, December 2026) is the closest. It cuts the same kind of surface prediction into pieces, weighs sheet links and steps with the published winding density and with small loops, solves windows by minimum cuts and joins them, re-solves five times with disturbed evidence to mark sure answers, writes one surface per turn, and outputs constraints for the spiral fit. It also found the doubtful traces w041 to w046 of PHerc0139 on its own.
- [sheetwalk](https://github.com/musicowololo-source/sheetwalk) (musicowololo-source, December 2026): counts along rays with the winding density as a second opinion on every gap, minimum cuts, recounts with random weights as confidence, a field along the sheets, and published surfaces of 21 scrolls.
- [windvote](https://github.com/Polymindefinitivo/windvote) (Polymindefinitivo, December 2026): the phases of the lasagna maps and the fibres vote, and the whole scroll is solved as one exact problem. Its normals get their sign by spreading from places clearly away from the axis.
- Others that number or separate wraps: [vesuvius-wraps](https://github.com/axquiles/vesuvius-wraps) (axquiles), [scrollturns](https://github.com/NikhilGogu/scrollturns) (NikhilGogu), [layercount](https://github.com/arandomhooman/layercount) (arandomhooman), [VOLUTA](https://github.com/AndreasHad04/pherc139-unrolled) (AndreasHad), [HoloLock](https://github.com/HassamGani/hololock) (HassamGani), [HerculeX](https://github.com/adambetka2/HerculeX) (adam), [OneSheet](https://github.com/praysimanjuntak/onesheet), [sheetvote](https://github.com/samvsnvsn/sheetvote), [spiral-fit-repair](https://github.com/TAUIL-Abd-Elilah/spiral-fit-repair), [winding-field](https://github.com/LimeGS/winding-field), [HercUnwrap](https://github.com/jimmylomro/hercUNet) and [cohomowind](https://github.com/ybkim95/cohomowind). The scroll team solves global windings on fibres (the fibre winding graph, and [fibre unwrapping in villa](https://github.com/ScrollPrize/villa/pull/3097)), and Chris Scheirer's ordering field cuts merged pieces of the prediction. [ScrollFiesta](https://github.com/Hob3rMallow/scrollfiesta_public) was the starting point of this project and has its own winding computation.

I read the code of lattice-unroll, turncount, sheetwalk and windvote after most of foliation was written, and copied none of it. What the evidence here supports as foliation's own:

- **The written surfaces score highest in the comparison on PHerc0139** (result 1), under one rule and one reference for all, with more of the traced papyrus covered.
- **Every patch of the prediction is a node**, not a coarser piece. The solve has 50 million patches in 2.4 million groups for 46 mm of PHerc0139, and the slab-by-slab solve has no windows to join.
- **Size-aware debris handling** (a second solve weakens the stacking of small sheets in proportion to their size) and **fibre pieces as nodes** of the same exact problem.
- **A second surface prediction fills gaps** only where the first has nothing within 8 voxels. Result 4 shows that this adds nothing measurable at the unseen height {RECTO_SHORT}, so I do not count it as an advance.

The certificate (a failed minimum cut at the optimum) is standard for this class of problem. lattice-unroll, turncount and windvote also solve exactly.

## Methods tried for this version, and dropped

After 0.4.0, {N_METHODS} further methods were tried at the development heights z 8320 and 9984 only, each against the same baseline and with the same unchanged benchmarks, one slab first. The bar was +0.5 points exact on papyrus at z 9984 without losses elsewhere.

{METHODS_TABLE}
