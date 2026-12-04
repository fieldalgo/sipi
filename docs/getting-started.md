# First calculation · Trace width and impedance

[한국어](getting-started.ko.md)

What happens to impedance when you widen a trace? Calculate the same cross-section twice in the browser. The example runs without installation or measurement files.

## Choose the cross-section

[Open the impedance calculator](https://sipi.fieldalgo.com/calculator/?lang=en#/impedance/catalog) and select **Microstrip → Single trace → Uniform dielectric**. The upper copper trace carries the signal and the metal plane below it is ground. Select a dimension field to highlight its position on the drawing.

![Microstrip with trace width W, dielectric height H and copper thickness T, alongside the impedance of the two trace widths](figures/first-microstrip-en.svg)

## Calculate the starting width

| Input | Value |
| --- | --- |
| Signal width W | 0.35 mm |
| Dielectric height H | 0.20 mm |
| Relative permittivity εr | 4.3 |
| Signal copper thickness T | 0.035 mm (35 µm) |

Leave **tan δ** at zero and the optional dimensions on automatic, then choose **Calculate impedance**. Read the characteristic impedance under **Impedance result**. It should be about **50.66 Ω**.

## Change just the width

Set **W** to **0.50 mm** and calculate again. Expect about **41.11 Ω**. Widening the trace on this stackup **lowered its impedance by about 9.55 Ω**. If your values differ appreciably, check that copper thickness is 0.035 mm and that you selected a single trace.

Continue with [a target width for a differential pair](trace-width.md) or [check sensitivity to mesh and box size](packages/sipi/tutorials/06-reading-accuracy.md).

## Install the development build

[Local installation and Python](local-install.md) covers the platform commands and installation checks.


```{toctree}
:hidden:
:maxdepth: 1

local-install
```
