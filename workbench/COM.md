# COM estimate in the eye & signal quality module

[한국어](COM.ko.md)

Below the eye, **COM estimate** (`#/eye/com` opens it) estimates the channel
operating margin of one differential thru with its FEXT and NEXT aggressors in
the style of IEEE 802.3 Clause 93 and Annex 93A (NRZ, 100GBASE-KR4 defaults). It
builds a saved `sipi.com-estimate/1` document from networks of Loss & channel and
runs it in the engine with the same request as `sipi run`
([method, document and limits](../docs/packages/sipi/com_estimate.md#saved-document-and-the-web-app)).
Every number comes from the engine.

**The result is an estimate, not a compliance result.** A notice next to every
result says so, with how far it was checked: against one reference implementation
(SiCoPR 1.3.2) on synthetic channels only, where COM agreed within 0.1 dB in 8 of
12 comparisons and all 4 misses were 0.5 m channels; on 5 higher-loss cases the
reference gave no result, so those are unchecked; and the chosen equalizer can differ
from the reference's choice even where COM agrees. It also lists what is not modelled
(802.3ck and later features, ERL, a board model). The panel shows no
pass/fail against a COM threshold.

| Group | Fields |
|---|---|
| Channel | the thru network and its ports in the order TX+, TX−, RX+, RX−; aggressors (FEXT or NEXT, a name, a network, and the aggressor's TX pair then the victim's RX pair) |
| Signal | reference impedance R₀ (Ω), bit rate (Gb/s), amplitude A_v (V), time limit (s); Annex 93A packages on or off with the TX and RX package lengths (mm) |
| COM parameters | DER₀, transmitter SNR, η₀ (V²/GHz), σ_RJ and A_DD (UI), f_r / f_b, CTLE gains and poles, the transmitter FFE values, the smallest main tap, DFE limits, the time grid, the voltage step, the band taper, A_fe, A_ne and the ICN order |
| Package parameters | C_d and C_p (pF), R_d (Ω) for TX and RX; Z_c, γ₀, a₁, a₂, τ |

Networks are four-port: a Touchstone file opened in Loss & channel with four port
names, or a line extracted there. Choosing a network fills its first four port
names. A new form holds the Clause 93 defaults; units are converted by moving the
decimal point, and an opened document keeps every number it holds. The result
lists COM and FOM, A_s and A_ni, the chosen CTLE gain and transmitter FFE, the
sampling point, the DFE weights, the noise terms, σ_XT, ICN and the number of
equalizer settings searched, and draws the equalized pulse around the sampling
point with the UI-spaced cursors marked.

**Save COM estimate** writes `sipi-com-estimate.json` (`sipi run FILE --output
result.json` runs it; above 256 KiB, the usual size with Touchstone networks, add
`--max-input-bytes 8388608`); **Export result** writes the receipt; **Open COM
estimate or result…** opens either, a receipt checked against its own input and not
run again. An edited input marks the result out of date and stops its export.
**Cancel calculation** stops a run. A run also stops at the form's time limit or at
the workbench's five-minute limit, whichever comes first (web and installed app alike).
The installed app accepts COM requests of up to 24 MiB, so the same documents open
there; other requests keep its 256 KiB limit. The engine refuses a document above its size
limits before calculating: more than 8 aggressors, 4096 equalizer settings, 10,000
frequencies per network, a window × samples per UI above 262,144, or 8 MiB of text
in the web app. With aggressors the frequencies must also be evenly spaced (steps within
1e-9 of their mean); files with whole-hertz or rounded frequencies often are not, and the
message gives their measured variation (files with 6 or 7 significant digits usually fail:
export on an evenly spaced grid at full precision). A thru alone runs on any grid. A file
that starts at 0 Hz is refused; drop that row.

| Command | Needs | Covers |
|---|---|---|
| `node --test workbench/tests/com.test.mjs` | Node | the new document in SI units (the Clause 93 defaults), aggressors and ports, exact unit conversion and reopening, the result lines, the notice with no verdict, Korean |
| `python -m pytest -q workbench/tests/test_com_adapter.py` | SIPI importable | canonical documents, refused requests, a document above 8 MiB, the receipt equal to `sipi run` byte for byte on the same platform, reopening and edit detection, Saved analysis on the same document |
| `node workbench/tests/com-browser.mjs STAGED_DIR [--largest]` | staged workspace, Chrome, the CLI | four networks in Loss & channel; the thru alone, with three aggressors and with packages: each browser file equal to `sipi validate` output and each exported receipt against `sipi run` of the saved file (`compare_receipts.py`: request byte for byte, numbers within 1e-9 relative or 1e-12 absolute; the CTLE gain, FFE and settings count exactly the same); the notice and no verdict; reopen and run again; the receipt reopened; a 1 s time limit; Cancel; a two-port thru, nine aggressors and a document above 8 MiB refused; out-of-date marking; Korean. `--largest` also runs the largest allowed document (`com_channels.py largest`) |
