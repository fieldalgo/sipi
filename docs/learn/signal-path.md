# From trace to receiver

[한국어](signal-path.ko.md)

Suppose two boards differ only in trace width. Will the receiver see the same signal? Start at the cross-section, then follow a wave down the line.

## Where does the current return?

A microstrip carries signal current on the trace and return current on the reference plane. The electric field extends from the trace toward that plane through the dielectric and the surrounding air. Select the width W or dielectric height H in the calculator to identify which part of this geometry you would change.

![Microstrip cross-section with width W highlighted and the reference plane beneath the dielectric](../figures/microstrip-browser.png)

## Predict the effect of widening the trace

For a low-loss line, the characteristic impedance is approximately **Z₀ ≈ √(L′/C′)**, with inductance and capacitance per unit length. On this stackup, a wider trace couples more strongly to the plane and has a lower characteristic impedance. In the [first calculation](../getting-started.md), widen the trace from 0.35 to 0.50 mm without changing H. The example moves from 50.66 to 41.11 Ω.

## Follow the wave to the load

Connect each of those ideal lossless lines to the same 50 Ω resistor. The voltage reflection coefficient at the load is **Γ = (Z<sub>L</sub> − Z₀)/(Z<sub>L</sub> + Z₀)**. The first line gives about −0.007 and the wider one about +0.098. The sign describes the polarity of the reflected voltage. Its magnitude is larger for the wider trace in this example.

A finite, lossy channel also attenuates the forward signal. Use the [channel exercise](../channel-loss.md) to read transmission (S21) and input reflection (S11) at the chosen frequency. Compare channels using the same length, port order and reference impedances.

## Read the received symbols

Frequency-dependent loss and reflections can spread a pulse into neighbouring symbol intervals. An eye diagram overlays those intervals to show the clearance between levels and the time available to sample a symbol. In the [receiver-eye exercise](../receiver-eye.md), compare the eye height and width after changing the bit rate while keeping the channel and transmit swing fixed.
