# SIPI documentation

[한국어](index.ko.md)

Use SIPI to design PCB traces and to study voltage drop on power planes. Start with a question about your board, enter its dimensions and material properties, then compare the calculated result with your design target. Calculations run on your computer in the local Workbench or in Python.

## Choose a starting point

**[Run your first calculation](getting-started.md).** Model a 0.35 mm copper trace over a ground plane. Find its characteristic impedance, widen the trace, and see how far it moves from 50 Ω. The example includes a cross-section drawing, units and a result you can check.

| What are you working on? | Open this guide |
| --- | --- |
| Find the width of a 100 Ω differential pair, compare channel loss, read an eye diagram or check a DC supply rail | [Design exercises](guide.md) |
| Decide whether a result is meaningful for your board | [Principles and interpreting results](interpretation.md) |
| Run a colleague’s saved input or repeat a calculation across a stackup table | [Save, rerun and automate](reproduce.md) |
| Look up a model, parameter, unit, command or file version | [Technical reference](reference.md) |

```{toctree}
:hidden:
:maxdepth: 2

Getting started <getting-started>
Design exercises <guide>
Interpreting results <interpretation>
Save and automate <reproduce>
Technical reference <reference>
```

## Read results with their model

A cross-section returns properties per unit length. Predicting the loss of a particular trace also requires a length, frequencies and material losses. Comparing against a measurement adds port order and reference impedances. Follow the [channel exercises](guide.md#networks-channels-and-touchstone) when those are the quantities you need.

## Develop and verify

The examples describe the development source. [Installation](getting-started.md) explains which engine to use. [Architecture](architecture.md), [validation](development.md), [release readiness](release.md) and [building the docs](documentation.md) cover work on SIPI itself.
