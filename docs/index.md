# SIPI documentation

[한국어](index.ko.md)

**Version** {sub-ref}`release`

**Useful links**　[Source repository](https://github.com/fieldalgo/sipi) | [Issue tracker](https://github.com/fieldalgo/sipi/issues) | [Contributing](../CONTRIBUTING.md) | [FieldAlgo](https://fieldalgo.com)

SIPI analyzes signal and power integrity in PCBs and packages. Calculate impedance from a trace cross-section, follow the signal through a channel to the receiver eye, or compare power-rail impedance with a load target.

If you have a stackup and trace width, start with the [first impedance calculation](getting-started.md). To investigate supply ripple, try the [first power-rail calculation](power-target.md). The [learning paths](learn/index.md) explain the physical quantities behind these examples.

::::{grid} 1 2 2 3
:gutter: 3

:::{grid-item-card} Getting started
:link: getting-started/index
:link-type: doc

Run your first cross-section or power-rail calculation in the browser.
:::

:::{grid-item-card} Learn
:link: learn/index
:link-type: doc

Follow the fields and currents that carry signals and supply power.
:::

:::{grid-item-card} User guide
:link: guide
:link-type: doc

Size traces, inspect channels and eyes, and analyze a power rail.
:::

:::{grid-item-card} API reference
:link: reference
:link-type: doc

Look up function arguments, units, model outputs and saved formats.
:::

:::{grid-item-card} Theory & validation
:link: theory/index
:link-type: doc

Examine assumptions, numerical sensitivity and validation evidence.
:::

:::{grid-item-card} Developer guide
:link: development/index
:link-type: doc

Set up a checkout, run the tests or contribute to the documentation.
:::

::::

## Input and unit conventions

| Quantity | Meaning in SIPI |
| --- | --- |
| Trace dimensions | The cross-section calculator takes mm. The Python geometry functions take m. A 35 µm copper thickness is 0.035 mm. |
| Trace spacing | For an edge-coupled pair on the same layer, S is the distance between the facing conductor edges. |
| Port order | S21 gives transmission from port 1 to port 2. Check the port order in the Touchstone file. |
| Power-rail target | Divide the allowed voltage change by the load-current step. A 50 mV allowance and a 2 A step give 25 mΩ. |

## Continue learning

The [signal-path lessons](learn/signal-path.md) connect cross-section impedance to reflections and the receiver eye. The [power-delivery lessons](learn/power-path.md) turn a load’s voltage requirement into a frequency-dependent check and show how to read the impedance graph.

```{toctree}
:hidden:
:maxdepth: 1

Getting started <getting-started/index>
Learn <learn/index>
User guide <guide>
API reference <reference>
Theory & validation <theory/index>
Developer guide <development/index>
```
