# Getting started with SIPI

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/README.md)

These tutorials are for PCB and signal-integrity engineers who are new to SIPI.
They walk through the common tasks in order, with short code that runs as
written; every Python block is run by the documentation test suite. Each one
links to the reference page that has the full contract, so read those when you
need more than the walk-through.

| # | Tutorial | You will learn | Run time |
|---|---|---|---|
| 1 | [Install and compute a first microstrip](01-first-microstrip.md) | Installing the development wheels, building a section from a template, reading Z0, εeff, delay, C and L | seconds |
| 2 | [Find the width of a 100 Ω differential pair](02-differential-pair.md) | Even/odd and differential impedance, a bounded width search with a refinement check | about 15 s |
| 3 | [Stackup materials and loss](03-materials-and-loss.md) | Frequency-dependent (causal) dielectric models per layer, metal loss, R, G and insertion loss | seconds |
| 4 | [Tolerance studies and yield](04-tolerance-and-yield.md) | Sampling manufacturing variation, keeping failed rows, a yield with a confidence bound | seconds |
| 5 | [Saved inputs, `sipi run` and receipts](05-saved-inputs-and-receipts.md) | Saving a calculation as JSON, running it from the command line, reproducing it | seconds |
| 6 | [Reading the accuracy of a result](06-reading-accuracy.md) | Mesh error, box truncation, the v1/v2 default boxes and what the published comparisons found | about 6 s |

All lengths are in metres and all results are SI (Ω, F/m, H/m, Ω/m, S/m).
Times are for one desktop core; they are a guide, not a guarantee.

The [overview](../overview.md) lists every capability and its limits.
