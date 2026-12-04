# Getting started with SIPI

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/README.md)

Choose the result you need. Each exercise supplies its own inputs, including when two exercises use the same example channel or cross-section.

- **Running your first calculation?** Start with the [microstrip](01-first-microstrip.md), then [change the mesh and outer box](06-reading-accuracy.md) to check the result.
- **Already have measured data?** Start with [Touchstone](08-touchstone.md) and check port order and reference impedances before comparing traces.
- **Want to see an eye diagram?** [Rerun the 25 Gb/s example](16-saved-eye-documents.md). To build the channel yourself, follow [the pulse-response exercise](12-channel-pulse-response.md).
- **Designing a supply rail?** [Calculate DC drop to the load](../../../power-plane-drop.md).

## First steps

| # | Tutorial | You will learn | Run time |
|---|---|---|---|
| 1 | [Install and compute a first microstrip](01-first-microstrip.md) | Installing the development wheels, building a section from a template, reading Z0, εeff, delay, C and L | seconds |
| 2 | [Find the width of a 100 Ω differential pair](02-differential-pair.md) | Even/odd and differential impedance, a bounded width search with a refinement check | about 15 s |
| 3 | [Stackup materials and loss](03-materials-and-loss.md) | Frequency-dependent (causal) dielectric models per layer, metal loss, R, G and insertion loss | seconds |
| 4 | [Tolerance studies and yield](04-tolerance-and-yield.md) | Sampling manufacturing variation, keeping failed rows, a yield with a confidence bound | seconds |
| 5 | [Rerun a saved input and read its result](05-saved-inputs-and-receipts.md) | Saving a calculation as JSON, running it from the command line, reproducing it | seconds |
| 6 | [Reading the accuracy of a result](06-reading-accuracy.md) | Mesh error, box truncation, the v1/v2 default boxes and what the published comparisons found | about 6 s |

## Loss and channels

Tutorials 7 to 11 build on the line model of tutorial 3.

| # | Tutorial | You will learn | Run time |
|---|---|---|---|
| 7 | [S-parameters and RLGC of a line](07-line-s-parameters.md) | A line's 2-port network, insertion and return loss, reusing RLGC for another length | seconds |
| 8 | [Touchstone files and reference impedance](08-touchstone.md) | Writing and reading Touchstone 2.0, comparing networks, renormalizing ports | seconds |
| 9 | [Mixed-mode S-parameters and crosstalk](09-mixed-mode-and-crosstalk.md) | Sdd/Scc/Scd of a coupled pair, terminated NEXT and FEXT | seconds |
| 10 | [Cascading a channel with lumped parts](10-cascading-a-channel.md) | A saved network assembly of a capacitor, a line and a pad | seconds |
| 11 | [Periodic time response](11-periodic-response.md) | A clock waveform through the line from S-parameters sampled at harmonics | seconds |

## Eyes and signal quality (experimental)

Tutorials 12 to 18 use the experimental eye-analysis functions; the saved
`sipi.eye/1` document of tutorial 16 is the supported way to keep a result.

| # | Tutorial | You will learn | Run time |
|---|---|---|---|
| 12 | [From a channel to a pulse response](12-channel-pulse-response.md) | Terminated transfer, resampling, pulse response and how to read the diagnostics | about 5 s |
| 13 | [Bit and statistical eyes](13-bit-and-statistical-eyes.md) | Bit eye, peak distortion, BER map, height and width at a target BER | about 5 s |
| 14 | [Opening the eye with FFE, CTLE and DFE](14-equalization.md) | Transmitter FFE, receiver CTLE and an ideal DFE, compared | about 5 s |
| 15 | [Compare crosstalk from a neighbouring trace](15-crosstalk-aggressors.md) | NEXT and FEXT aggressors; microstrip against stripline | about 9 s |
| 16 | [Save and rerun a 25 Gb/s eye diagram](16-saved-eye-documents.md) | A saved eye with a Touchstone channel, `sipi run` and its diagnostics | about 7 s |
| 17 | [Compare NRZ and PAM4 at the same bit rate](17-pam4.md) | NRZ against PAM4 at the same bit rate, level mismatch | about 5 s |
| 18 | [Material models and the eye](18-materials-and-the-eye.md) | Constant tan δ against a causal model: precursor warning and eye | about 9 s |

All lengths are in metres and all results are SI (Ω, F/m, H/m, Ω/m, S/m).
Times are for one desktop core; they are a guide, not a guarantee.

The [overview](../overview.md) lists every capability and its limits; the
[glossary](../glossary.md) gives the English and Korean terms.

```{toctree}
:hidden:
:maxdepth: 1

01-first-microstrip
02-differential-pair
03-materials-and-loss
04-tolerance-and-yield
05-saved-inputs-and-receipts
06-reading-accuracy
07-line-s-parameters
08-touchstone
09-mixed-mode-and-crosstalk
10-cascading-a-channel
11-periodic-response
12-channel-pulse-response
13-bit-and-statistical-eyes
14-equalization
15-crosstalk-aggressors
16-saved-eye-documents
17-pam4
18-materials-and-the-eye
```
