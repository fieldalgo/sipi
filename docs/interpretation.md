# Interpret impedance, loss and eye results

[한국어](interpretation.ko.md)

A cross-section answers a question about a uniform line per metre. A network adds a length and ports. An eye adds a transmitter, channel terminations and a sampling rule. Choose the result that represents the quantity you want to compare.

## Which impedance belongs in the comparison?

| Design question | Read | Conditions to record |
|---|---|---|
| Does the trace geometry give about 50 Ω? | Single-trace, quasi-static `z0` (Ω) | Width, height, thickness, dielectric, return conductors, mesh and outer box |
| How does a lossy forward wave propagate at one frequency? | Complex characteristic impedance `Zc` (Ω) and propagation constant `γ` (1/m) | Frequency in Hz, metal and dielectric loss models. A target for Re(Zc) leaves the imaginary part free. |
| What impedance does a differential pair present? | For an exchange-symmetric pair, Zdiff = 2 Zodd and Zcommon = Zeven/2. For an asymmetric lossy pair, select the forward differential or common excitation. | Signal order and launch. Zdd uses zero common current, Zcc uses zero differential current. Coupling can persist downstream. |
| How much signal is reflected by a finite line? | Input reflection S11 at the stated port reference (often 50 Ω) | Frequency grid, line length, port order, reference impedances and reference planes |

Enter geometry in metres and frequency in Hz in the Python API unless the parameter specifies another unit. For example, 0.35 mm is `0.35e-3` m. R, L, G and C are per-unit-length matrices in Ω/m, H/m, S/m and F/m. Multiply the phase delay in s/m by the length in metres to get phase delay in seconds. See the [public API](packages/sipi/api.md), [forward pair targets](packages/sipi/pair_line_goal.md) and [propagation conventions](packages/sipi/propagation.md).

## Is the difference larger than the numerical sensitivity?

Suppose the model gives 50.1 Ω for one trace and 50.2 Ω for another. Check how each answer moves under two separate changes before ranking them.

1. Hold the section and box fixed. Halve `edge_size`, `far_size` and `grade`, then compare both impedances with their original values.
2. At comparable mesh resolution, widen the computational box or increase the air height at an open wall. Preserve the physical reference planes and stackup. Record the change caused by the outer boundary separately.
3. Compare the observed shifts with the 0.1 Ω design difference and with your allowed error. If a shift is of comparable size, resolve it before assigning significance to that difference. A repeat run with identical settings checks reproducibility.

For a saved cross-section or template section, `sipi run section.json --diagnostic accuracy` adds a refined solve. In the accuracy report, `discretization` gives the base value, refined value and estimated relative error. The estimate uses an assumed order and a safety factor calibrated on specific sections. For the outer box, `recorded-bound` identifies a studied rule and range, `not-applicable` calls for a separate box check, and `not-studied` identifies a family outside that evidence. For an explicit line-resolution assessment, `completed` says all requested calculations ran. Check `accepted` to learn whether every selected comparison met its tolerance. [Mesh and box example](packages/sipi/tutorials/06-reading-accuracy.md) · [Accuracy report](packages/sipi/accuracy.md) · [Line resolution](packages/sipi/line_resolution.md)

### Manufacturing spread and yield

A sweep or a set of dimensional corners shows how impedance changes across the specified values. For a probability of meeting a specification, use independent manufactured specimens drawn from the stated distribution. In a paired, finite-frequency study, one specimen counts as one trial across **both** impedances and **all** specified frequencies. Failed calculations leave unknown labels. Read the reported confidence interval before accepting a candidate against a minimum yield. A lower bound at or above the minimum passes, an upper bound below it fails, and a straddling interval leaves the decision undetermined. [Sampling models](packages/sipi/study.md) · [Joint yield over frequencies](packages/sipi/sampled_panel_pair_yield.md)

## Separate propagation attenuation from port loss

The forward-wave amplitude varies as exp(−αℓ), where α = Re(γ) in Np/m and ℓ is length in metres. For a matched uniform line, 1 Np/m over 0.1 m gives about 0.87 dB of attenuation. For a two-port result, read S21 in the forward direction. With `abs(S21) = 0.5`, the magnitude in dB is −6.02 dB and insertion loss is +6.02 dB. With `abs(S11) = 0.1`, return loss is 20 dB and 1% of the incident power is reflected for real reference impedances. Reflections can make the finite-line insertion loss differ from the attenuation calculated from α alone. [Line S-parameters](packages/sipi/tutorials/07-line-s-parameters.md)

For a measured coupon, first map its ports to the model's near and far ends and align reference impedance, reference planes and frequency points. A phase difference that grows with frequency can come from extra electrical length. The [measured-versus-model example](packages/sipi/network_comparison.md) compares a 120 mm coupon model with a 100 mm line, accounts explicitly for the extra delay, then examines the remaining magnitude difference.

## What does the eye opening measure?

Eye height is in volts at the observed terminals. Eye width is in unit intervals (UI), the number of symbol periods. At 10 Gbaud, 1 UI is 100 ps, so a width of 0.6 UI corresponds to 60 ps. State the symbol rate, source amplitude, source/load impedances, pulse response and samples per UI with either value.

A **bit eye** reports the smallest high level minus the largest low level at each sampling phase for the supplied repeating pattern. A **statistical eye** uses independent equiprobable symbols and the specified noise and jitter. Its height and width depend on the target bit error rate (BER), voltage grid and time grid. Changing the target changes the opening. For PAM4 retain the lower, middle and upper openings separately. To compare two channels, use the same stimulus, equalization, observation point and BER target. The modelled opening describes those assumptions. Receiver qualification needs evidence for the actual receiver and channel. [Pulse response](packages/sipi/tutorials/12-channel-pulse-response.md) · [Bit and statistical eyes](packages/sipi/eye_diagram.md) · [Save the comparison inputs](reproduce.md)
