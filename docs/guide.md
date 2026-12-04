# Analysis guides

[한국어](guide.ko.md)

<span id="user-guide"></span>

Choose the question that matches your design. Each guide opens the calculator and takes you from input to a result you can interpret.

## Cross-sections and impedance

**[Find the width of a 100 Ω pair](trace-width.md)**. Fix the gap, vary the trace width and check that the target falls inside the fabrication range.

## Networks, channels and Touchstone

**[Read channel transmission loss](channel-loss.md)**. Start with a model line or measurement and distinguish S21 from S11 at a chosen frequency.

## Time responses and eyes

**[Check the receiver eye](receiver-eye.md)**. Choose a channel and compare eye height in volts and width in UI under matching signal conditions.

## Power integrity

**[Find where the rail exceeds its target](power-target.md)**. Compare the impedance seen by a load with its target in mΩ and locate the affected frequencies on the graph.

[DC plane drop](power-plane-drop.md) compares the voltages at two loads carrying steady current.

## More exercises

[All 18 numerical tutorials](packages/sipi/tutorials/README.md) · [Save and rerun an input](reproduce.md)

```{toctree}
:hidden:
:maxdepth: 1

trace-width
channel-loss
receiver-eye
power-target
packages/sipi/tutorials/README
power-plane-drop
```
