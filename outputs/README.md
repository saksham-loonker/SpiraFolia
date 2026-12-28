# SpiraFolia surface downloads

The SpiraFolia project uses the program `foliation` to reconstruct scroll surfaces. Each filename records the program version, scroll identifier and slice range. For example, `foliation-0.5.0-PHercParis4-z13824-14592.zip` contains Scroll 1 surfaces for z 13824–14592.

Open the matching `.README.txt` to check the inputs and scores before downloading a ZIP. You can inspect the exported surfaces without installing the program.

To reproduce a run, follow the [installation instructions](../README.md#installation) and [command examples](../README.md#use). Use `foliation-scroll` to generate surfaces and `foliation-pcl` to export winding constraints.

## Current archive checksums

Four archives contain confidence TIFFs and weighted winding constraints. The z 13824 archive contains the original geometry and winding export, with smaller pieces flagged in turns.json. Its preregistered confidence score remains unrun.

| Archive | Bytes | SHA-256 |
|---|---:|---|
| [foliation-0.5.0-PHerc0139-z3072-7936.zip](foliation-0.5.0-PHerc0139-z3072-7936.zip) | 67,253,494 | `fcc3aeb2b748e931d33a6c1b108b874ea838c47831181c029c85b71f428e5a0c` |
| [foliation-0.5.0-PHercParis4-z13824-14592.zip](foliation-0.5.0-PHercParis4-z13824-14592.zip) | 26,487,434 | `0950820fa6c79577ac41b47b68480c7bda1e722e305c53254d607ece988bcc7d` |
| [foliation-0.5.0-PHercParis4-z15232-16000.zip](foliation-0.5.0-PHercParis4-z15232-16000.zip) | 23,202,192 | `d1c435dd9c1fbb4aa635fbf7992b174687c9c9eb77f0895d2005134b026226b0` |
| [foliation-0.5.0-PHercParis4-z8320-9088.zip](foliation-0.5.0-PHercParis4-z8320-9088.zip) | 25,170,559 | `54abd546c56c699512353e6ff26e310c9e636c704284eda062df3a7173776545` |
| [foliation-0.5.0-PHercParis4-z9984-10752.zip](foliation-0.5.0-PHercParis4-z9984-10752.zip) | 26,834,767 | `8396792c23dde7ce6949837527be0969146c22e836a5f5357a594cfea2e55301` |

## Validation with villa

The native vc_reader reader from villa 9adb258 agreed with the raw TIFF coordinates and validity masks on all 1,848 pieces. vc_object_ingest reported zero problems for both inputs in every archive. The linking detector creates at most one edge per point.

| Archive region | Pieces | Confidence TIFFs | Linked points | Total points |
|---|---:|---:|---:|---:|
| PHerc0139-z3072-7936 | 450 | 450 | 165,253 | 165,433 |
| PHercParis4-z13824-14592 | 337 | 0 | 41,628 | 41,683 |
| PHercParis4-z15232-16000 | 339 | 339 | 38,544 | 38,609 |
| PHercParis4-z8320-9088 | 370 | 370 | 39,795 | 39,878 |
| PHercParis4-z9984-10752 | 352 | 352 | 36,320 | 36,441 |
