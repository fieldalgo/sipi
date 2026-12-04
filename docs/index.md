# SIPI handbook

[한국어](index.ko.md)

:::{container} sipi-lead

**First calculation · Transmission-line impedance**

Start with one trace over a ground plane. Keep the stackup fixed and widen the copper to see what happens to a line that starts near 50 Ω.

[Follow the first calculation in your browser](getting-started.md)

![Cross-section from the calculator with signal width W highlighted above the dielectric and ground plane](figures/microstrip-browser.png)
:::

## What are you designing?

:::{container} sipi-paths

- [Find a trace width for a target impedance](trace-width.md)
  A differential pair with a known stackup and gap
- [Read the transmission loss of a channel](channel-loss.md)
  A model line of known length or a measured Touchstone file
- [Check the eye opening at the receiver](receiver-eye.md)
  A digital link with a channel and symbol rate
- [Find where a power rail exceeds its target](power-target.md)
  A plane pair, decoupling capacitor and load impedance limit
:::

## While you work

[Assess accuracy](interpretation.md) · [Save and rerun a design](reproduce.md) · [Look up models, units and APIs](reference.md) · [Install locally](local-install.md)


```{toctree}
:hidden:
:maxdepth: 1

First calculation <getting-started>
Analysis guides <guide>
Read results <interpretation>
Save and automate <reproduce>
Technical reference <reference>
```
