## Related work, and what is new here

Integer wrap numbers from exact minimum cuts, and one tifxyz per wrap, are **not** new here. Others did it before or at the same time:

- [lattice-unroll](https://github.com/mrwatts88/lattice-unroll) (Matt Watts, November 2026) was first: exact integer windings by repeated minimum cuts on the published spiral tracks, one tifxyz per winding.
- [turncount](https://github.com/YKZidan/turncount) (YKZidan) is the closest: pieces of the same surface prediction, links and steps weighted by the published winding density, minimum cuts in windows that are then joined, disturbed re-solves as confidence, one surface per turn. It also found, on its own, the doubtful wraps w041 to w046 in the PHerc0139 traces.
- [sheetwalk](https://github.com/musicowololo-source/sheetwalk) (musicowololo-source): ray crossings with the winding density as a second opinion, minimum cuts, a confidence per place, and surfaces released for 21 scrolls.
- [windvote](https://github.com/Polymindefinitivo/windvote) (Polymindefinitivo): the phase of the lasagna maps and the fibres vote, solved for a whole scroll to the exact optimum.
- [vesuvius-wraps](https://github.com/axquiles/vesuvius-wraps) (axquiles), [scrollturns](https://github.com/NikhilGogu/scrollturns) (NikhilGogu), [layercount](https://github.com/arandomhooman/layercount) (arandomhooman), [VOLUTA](https://github.com/AndreasHad04/pherc139-unrolled) (AndreasHad), [HoloLock](https://github.com/HassamGani/hololock) (HassamGani), [HerculeX](https://github.com/adambetka2/HerculeX) (adam), [winding-field](https://github.com/LimeGS/winding-field) and [HercUnwrap](https://github.com/jimmylomro/hercUNet) number or separate wraps in other ways. The scroll team's own fibre winding graph and [fibre unwrapping](https://github.com/ScrollPrize/villa/pull/3097) solve global windings on fibres, and Chris Scheirer's ordering field cuts merged pieces of the prediction.

