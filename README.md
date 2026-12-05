# sipi — signal and power integrity of PCB cross-sections

[English handbook](https://sipi.fieldalgo.com/docs/) · [한국어 사용 설명서](https://sipi.fieldalgo.com/docs/ko/)

[Design exercises](https://sipi.fieldalgo.com/docs/guide.html) ([한국어](https://sipi.fieldalgo.com/docs/ko/guide.html)) cover trace impedance, channel loss, signal quality and DC voltage drop.

[Build the searchable English/Korean documentation site](https://github.com/fieldalgo/sipi/blob/main/docs/documentation.md)
([한국어](https://github.com/fieldalgo/sipi/blob/main/docs/documentation.ko.md)).

[Suite documentation](https://github.com/fieldalgo/openphysics/blob/main/docs/README.md)

[Local UI](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/local_ui.md) ([한국어](https://github.com/fieldalgo/sipi/blob/main/docs/locales/ko/pages/packages/sipi/local_ui.md)):
the development wheel opens the existing workbench with `sipi` or `sipi gui`.
[Saved-input commands](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/cli.md) provide `sipi validate` and
`sipi run` without a GUI, using the same versioned inputs and execution receipts.
[Stackup and result tables](https://sipi.fieldalgo.com/docs/packages/sipi/table_exchange.html) ([한국어](https://sipi.fieldalgo.com/docs/ko/packages/sipi/table_exchange.html))
convert CSV stackups to those inputs and receipts to CSV result tables with `sipi table`.
These are development-wheel capabilities. The next planned SIPI product version is **0.0.2**.

Per-unit-length parameters of printed-circuit-board transmission lines from
their cross-section: layered/local dielectrics, rectangular, tapered or polygonal traces, quasi-static
(quasi-TEM) analysis on the galerkin finite-element engine with meshes from
meshine. Depends on numpy, scipy, galerkin and meshine.

```python
from sipi import CrossSection, Layer, Trace

cs = CrossSection(
    layers=[Layer("FR-4", 0.2e-3, eps_r=4.3, tan_delta=0.02), Layer("air", 4e-3)],
    traces=[Trace("sig", x=0.0, width=0.35e-3, y=0.2e-3, thickness=35e-6)],
    width=8e-3)
line = cs.analyze()
line.z0, line.eps_eff        # about 50.8 ohm and 3.13
line.C, line.L, line.G(1e9)  # per-metre matrices
```

It computes the capacitance, inductance and dielectric-conductance matrices,
single-line impedance, effective permittivity and delay, and coupled-line
even/odd modes. Results are checked against exact parallel-plate, coaxial and
Cohn stripline solutions and the Hammerstad–Jensen microstrip formulas; the
[documentation](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/overview.md) lists the observed numerical errors
and the checks a user should run (mesh refinement and box truncation).

[Templates, JSON input and target-impedance design](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/design.md)
reuse the same engine with input validation and a separate mesh-refinement check.

[Impedance tolerance studies](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/study.md) preserve correlated samples, fixed-pitch geometry, failed rows and descriptive statistics.

Power integrity: `PowerPlane` solves the DC voltage drop (IR drop) on a copper
plane fed by regulators and loaded by devices, checked against exact strip,
annulus and two-pad references.

[Uniform-line networks](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/network.md) convert explicit RLGC
to 2N-port S, differential/common waves and single-ended Touchstone 2.0 output.
Conductor resistance is a mandatory modelling input to those network functions.
[Causal surface roughness and line JSON v2](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/roughness.md)
add explicit sphere populations while preserving the version-1 input contract.

[High-frequency surface loss](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/conductor.md) separately
extracts signal/return R and internal L with explicit validity checks.

[Periodic network response](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/periodic.md) applies explicit
DC and uniform harmonics to real power waves, with voltage/current output.
[Lossless scalar startup](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/startup.md)
and [finite RLGC circuits](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/rlgc_startup.md)
provide time responses under explicit initial and boundary conditions.
Experimental [AC plane-pair impedance](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/plane_pair.md)
and [power distribution networks](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/pdn.md)
cover one plane pair. [Via models](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/via.md)
are quasi-static and record an upper frequency. These models do not supply a
general Maxwell transient solver, arbitrary full-wave interconnect transitions
or coupling between multiple plane pairs. Layout import is not implemented.

Licensed under Apache-2.0; see [LICENSE](https://github.com/fieldalgo/sipi/blob/main/LICENSE) and [NOTICE](https://github.com/fieldalgo/sipi/blob/main/NOTICE).

[Centred trapezoidal conductors and planar coatings](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/manufacturing_sections.md)
use actual polygonal geometry. Rectangular inputs retain the original mesh and JSON v1;
tapered inputs use strict JSON v2. Simple polygonal local dielectric regions use
[geometry JSON v3](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/polygon_sections.md); curved or holed mask regions are unsupported.

[Normal-thickness films](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/conformal_coating.md) cover single/pair traces and
[coplanar sections](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/conformal_coplanar.md), including finite coplanar grounds.
[Principal-axis dielectrics](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/principal_dielectrics.md) and
[full characteristic matrices](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/characteristic.md) retain explicit material and propagation limits.

Frequency-dependent dielectric models and fixed-mesh extraction are available in
`sipi.dielectric`; see the [contract and validation](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/dielectrics.md).
Conductor resistance and internal inductance are not extracted by this API.

[Frequency-line input JSON](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/line_model.md) combines geometry,
material dispersion, explicit metal loss and RLGC/S on one shared mesh.

[DC/AC metal-volume current diffusion](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/conductor_diffusion.md) extracts R and total L from finite metal regions, with an explicit magnetic boundary and skin-depth resolution gate. The matched line API below supplies the corresponding dielectric extraction.

[Matched finite-metal/dielectric RLGC and versioned JSON](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/volume_line.md)
reuse one conforming geometry, with finite material extent and explicit outer boundaries.

[Touchstone input and explicit network comparison](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/touchstone.md)
read supported single-ended S samples without guessing port correspondence or extrapolating.
[Touchstone 2.0, mixed-mode and noise files](https://sipi.fieldalgo.com/docs/packages/sipi/touchstone2.html) ([한국어](https://sipi.fieldalgo.com/docs/ko/packages/sipi/touchstone2.html))
are read and written with explicit mixed-mode and noise choices.
[Saved measured-versus-model comparison](https://sipi.fieldalgo.com/docs/packages/sipi/network_comparison.html) ([한국어](https://sipi.fieldalgo.com/docs/ko/packages/sipi/network_comparison.html))
records port pairs, references, delay removal, frequency alignment, quantities and limits as `sipi.network-comparison/1`.

[Terminated V/I and frequency crosstalk](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/termination.md) use explicit passive source/load impedances and named victim ports.

[Saved circuit inputs](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/circuit_document.md) reproduce network extraction and source/load responses in one versioned JSON document.

[A single signal via](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/via.md) ([한국어](https://github.com/fieldalgo/sipi/blob/main/docs/locales/ko/pages/packages/sipi/via.md)) becomes a two-port network
from its stackup, pads, antipads, backdrill and ground-via ring, with a recorded upper frequency.

[Passive lumped RLC branches](https://github.com/fieldalgo/sipi/blob/main/docs/packages/sipi/lumped_network.md) share the network, circuit,
assembly and transformation contracts, with exact DC open/short behavior and saved inputs.
