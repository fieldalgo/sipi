# Check the eye opening at the receiver

[한국어](receiver-eye.ko.md)

An eye diagram overlays symbol intervals of the received waveform. Use it to examine how much voltage and timing margin a channel offers at a given signaling rate.

## Prepare the channel and signal

1. [Open Eye & signal quality](https://sipi.fieldalgo.com/calculator/?lang=en#/eye). If the channel list is empty, go to **Loss & channel** in the same calculator, calculate a line or open a Touchstone file, then return and select that channel.
2. Check the driven and observed ports against the signal path. For a first run choose **NRZ**, then enter the bit rate (Gb/s) and peak-to-peak transmit swing (V) for the design.
3. Choose **Calculate eye**. Read any warnings about the channel bandwidth or frequency spacing alongside the result.

## Read height and width

**Eye height (V)** is the voltage clearance between levels at the sampling instant. **Eye width (UI)** expresses timing clearance as a fraction of a symbol period. At 10 Gb/s NRZ, one UI is 100 ps, so a width of 0.6 UI is 60 ps. Read a statistical eye at the specified target bit error rate (BER).

![Bit-eye histogram and statistical BER map from the saved 25 Gb/s example](figures/saved-eye.png)

In the saved 25 Gb/s example the statistical opening at a target BER of 10⁻¹² is about 0.235 V high and 0.563 UI wide.

When comparing channels, keep swing, rate, equalization, noise, jitter and target BER the same. For PAM4 inspect the lower, middle and upper openings individually.

[Follow the saved 25 Gb/s example](packages/sipi/tutorials/16-saved-eye-documents.md) · [Statistical-eye assumptions](packages/sipi/tutorials/13-bit-and-statistical-eyes.md)
