# Read the transmission loss of a channel

[한국어](channel-loss.ko.md)

Once you know the cross-section, give the line a length to see how much signal reaches the receiver. A measured Touchstone file can supply the channel directly.

## Obtain a curve

[Open Loss & channel](https://sipi.fieldalgo.com/calculator/?lang=en#/channel). Use whichever input you have.

- **A model line.** In the current design’s model line controls, check the length (mm), start and stop frequencies (GHz), frequency point count and reference impedance (Ω). Choose **Calculate line**.
- **A measurement.** Open the file under Touchstone. Name the ports in the order recorded in the file.

## Read S21 and S11

For a two-port line driven at port 1 and observed at port 2, **S21** is transmission and **S11** is input reflection. Select S21 on the magnitude graph and read its dB value at the frequency of interest. For example, −6 dB means the transmitted wave amplitude is about half the incident amplitude, giving 6 dB of insertion loss.

![Insertion and return loss versus frequency for the 100 mm microstrip example](figures/line-loss.svg)

This figure uses the 100 mm line example. It plots insertion loss as a positive quantity, so a rising insertion-loss curve means less transmitted signal.

Match frequency, port order and reference impedance when comparing lines or measurements. To study this channel in time, continue to the eye analysis in the same workspace.

[Check the receiver eye](receiver-eye.md) · [Touchstone files and port references](packages/sipi/tutorials/08-touchstone.md)
