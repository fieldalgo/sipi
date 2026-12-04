# User guide

[한국어](guide.ko.md)

Choose a task below, then follow the linked tutorial or contract. For a new
installation, begin with [Getting started](getting-started.md). The
[reference catalog](reference.md) includes the detailed model families beyond
these common routes.

## Cross-sections and impedance

Start from a [microstrip](packages/sipi/tutorials/01-first-microstrip.md) or
[differential pair](packages/sipi/tutorials/02-differential-pair.md). The
[cross-section overview](packages/sipi/overview.md) defines geometry and units;
[templates and design](packages/sipi/design.md) describe saved input and bounded
target searches. Use [manufacturing sections](packages/sipi/manufacturing_sections.md)
for trapezoidal traces and planar coatings, or
[polygon sections](packages/sipi/polygon_sections.md) for explicit local geometry.

Check [mesh and box sensitivity](packages/sipi/tutorials/06-reading-accuracy.md)
separately. An [optional accuracy estimate](packages/sipi/accuracy.md) retains its
assumptions and measured coverage; it is not a universal error bound.

## Materials, loss and manufacturing variation

The [materials tutorial](packages/sipi/tutorials/03-materials-and-loss.md) connects
dielectric and conductor models to line loss. Continue with
[dispersive dielectrics](packages/sipi/dielectrics.md),
[Debye fitting](packages/sipi/dielectric_fit.md),
[surface conductor loss](packages/sipi/conductor.md) and
[roughness](packages/sipi/roughness.md). These models have distinct frequency,
skin-depth and geometry limits.

For manufacturing variation, follow the
[tolerance and yield tutorial](packages/sipi/tutorials/04-tolerance-and-yield.md).
[Studies](packages/sipi/study.md) retain failed rows and correlated samples;
[yield calculations](packages/sipi/yield.md) state their confidence assumptions.

## Networks, channels and Touchstone

Build [line S-parameters](packages/sipi/tutorials/07-line-s-parameters.md), then
[exchange Touchstone data](packages/sipi/tutorials/08-touchstone.md). Read the
[Touchstone 2.0 contract](packages/sipi/touchstone2.md) for mixed-mode and noise
choices, and [network comparison](packages/sipi/network_comparison.md) for explicit
port correspondence and frequency alignment.

Use [mixed-mode and crosstalk](packages/sipi/tutorials/09-mixed-mode-and-crosstalk.md)
for differential channels, [channel assembly](packages/sipi/tutorials/10-cascading-a-channel.md)
for connected elements, and [terminations](packages/sipi/termination.md) for
source/load voltages, currents and NEXT/FEXT. The
[via](packages/sipi/via.md) and [differential via](packages/sipi/via_pair.md)
models state their own section assumptions and frequency limits.

## Time responses and eyes

[Periodic response](packages/sipi/tutorials/11-periodic-response.md) uses explicit
DC and harmonics. [Lossless startup](packages/sipi/startup.md) and
[finite RLGC circuits](packages/sipi/rlgc_startup.md) cover different initial-value
models; choose the model that matches the excitation and boundaries.

For sampled-channel eye analysis, begin with
[pulse response](packages/sipi/tutorials/12-channel-pulse-response.md), then
[bit and statistical eyes](packages/sipi/tutorials/13-bit-and-statistical-eyes.md),
[equalization](packages/sipi/tutorials/14-equalization.md) and
[PAM4](packages/sipi/tutorials/17-pam4.md). These experimental calculations expose
diagnostics and assumptions. Keep reproducible inputs with the
[saved eye document](packages/sipi/eye_document.md).

## Power integrity

The [cross-section overview's DC plane section](packages/sipi/overview.md#power-planes-dc-voltage-drop-ir-drop)
explains `PowerPlane`, voltage drop and terminal currents.
[Plane-pair impedance](packages/sipi/plane_pair.md) and the
[power distribution network model](packages/sipi/pdn.md) are experimental routes
for one plane pair. Read their excitation, boundary and model limits before
applying them to a board.

## Save, run and compare work

The [saved-input tutorial](packages/sipi/tutorials/05-saved-inputs-and-receipts.md)
introduces versioned documents and execution receipts. Continue with the
[CLI](packages/sipi/cli.md), [JSON schemas](packages/sipi/json_schemas.md),
[execution records](packages/sipi/execution_record.md),
[projects](packages/sipi/project.md) and
[table exchange](packages/sipi/table_exchange.md).
The [local workbench](packages/sipi/local_ui.md) provides a graphical route to the
installed engine; [web calculation costs](packages/sipi/web_cost.md) explain
budgets and browser limitations.

For precise spellings and units, consult the [public API](packages/sipi/api.md)
and the [English–Korean glossary](packages/sipi/glossary.md).
