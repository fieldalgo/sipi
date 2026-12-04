# Design exercises

[한국어](guide.ko.md)

<span id="user-guide"></span>

Choose the calculation that matches the decision you need to make. The [first calculation](getting-started.md) introduces the local Workbench and a Python example. Each exercise below identifies its own inputs and the result to inspect.

## Cross-sections and impedance

**What trace width will meet the impedance target?** Start with the stackup drawing. Identify the reference plane, measure the dielectric height and copper thickness, and decide whether width or gap is free to change. Use the [model chooser](choose-model.md) for coatings, cutouts, asymmetric pairs and other structures.

Follow [the 100 Ω differential-pair exercise](packages/sipi/tutorials/02-differential-pair.md) to vary the width of two identical traces with the gap held fixed. Compare the result on two mesh resolutions before accepting the selected width. For a single trace, start with [the microstrip](packages/sipi/tutorials/01-first-microstrip.md).

### Materials, loss and manufacturing variation

A width that meets the target at nominal dimensions can miss it after fabrication. [Vary the tolerances](packages/sipi/tutorials/04-tolerance-and-yield.md) to see which samples meet the specification. Keep failed evaluations visible in the results. If your question is about loss instead, [choose a dielectric and conductor model](packages/sipi/tutorials/03-materials-and-loss.md) before converting the line to a channel.

## Networks, channels and Touchstone

**How much signal reaches the receiver at my frequency of interest?** If you know the cross-section and material losses, [calculate a two-port line](packages/sipi/tutorials/07-line-s-parameters.md) and inspect transmission and reflection for the chosen length. If you already have S-parameter data, [start with a Touchstone file](packages/sipi/tutorials/08-touchstone.md). Match port order, reference impedance and frequency points before comparing two curves.

Carry the same ports into [a differential channel and crosstalk calculation](packages/sipi/tutorials/09-mixed-mode-and-crosstalk.md). To include components between the ends, [connect a capacitor, line and pad](packages/sipi/tutorials/10-cascading-a-channel.md). Use [periodic response](packages/sipi/tutorials/11-periodic-response.md) for a repeated clock.

## Time responses and eyes

**Can the receiver distinguish the bit levels at the sampling instant?** An eye diagram overlays many bit intervals. Start with a [saved 25 Gb/s example](packages/sipi/tutorials/16-saved-eye-documents.md) to see what height in volts and width in unit intervals look like for one channel. The example keeps the settings needed to repeat the analysis.

To build your own case, go from [channel to pulse](packages/sipi/tutorials/12-channel-pulse-response.md), then [pulse to bit and statistical eyes](packages/sipi/tutorials/13-bit-and-statistical-eyes.md). Change one condition at a time with [equalization](packages/sipi/tutorials/14-equalization.md), [neighbouring traces](packages/sipi/tutorials/15-crosstalk-aggressors.md), [PAM4 signalling](packages/sipi/tutorials/17-pam4.md) or [dielectric dispersion](packages/sipi/tutorials/18-materials-and-the-eye.md). The underlying eye functions are experimental. A statistical opening depends on the channel bandwidth, equalizer assumptions, noise, jitter and target bit error rate.

## Power integrity

**How much voltage reaches each load?** [Calculate DC drop on a copper plane](power-plane-drop.md) with a 1 V supply and two loads. Inspect the voltage map, compare the two contact voltages and check the total supply current. For frequency-dependent supply impedance, continue separately with [a power/ground plane pair](packages/sipi/plane_pair.md) and [decoupling and target impedance](packages/sipi/pdn.md). Those models are experimental and evaluate the specified plane pair and sampled frequencies.

## Save, run and compare work

[Save the input and rerun it](reproduce.md) to share a case or compare design variants. Use [the complete exercise index](packages/sipi/tutorials/README.md) to find an individual example by its inputs and output.

```{toctree}
:hidden:
:maxdepth: 1

packages/sipi/tutorials/README
power-plane-drop
```
