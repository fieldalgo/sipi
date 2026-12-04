# Find where a power rail exceeds its target

[한국어](power-target.ko.md)

Use the allowed voltage excursion and load-current step to set a target impedance. The default example shows which frequencies exceed that limit at the load.

## Identify the load and its target

[Open power delivery](https://sipi.fieldalgo.com/calculator/?lang=en#/power). On the plane drawing, **ic** is the load, **c1** is its decoupling capacitor and **vrm** is the regulator. The example allows 5% ripple on a 1 V rail. Divide the allowed 50 mV excursion by the 2 A load step to get a **25 mΩ** target.

## Follow a band to the graph

1. Keep the defaults and choose **Calculate PDN impedance**. The target is checked from 10 kHz through 100 MHz in this example.
2. Under the plane drawing, read the bands above target at **ic**. The example gives **187.6 kHz–3.751 MHz** and **7.76 MHz–100 MHz**.
3. Select either band to highlight its frequency range and load curve on the impedance graph. Where the curve is above the target line, the impedance magnitude |Z| seen by that load exceeds 25 mΩ.

![Default ic impedance curve with the first band above 25 mΩ highlighted from 187.6 kHz to 3.751 MHz](figures/pdn-target-en.png)

The displayed endpoints are the first and last calculated frequencies above target in each band. If you change capacitor value or placement, calculate again before comparing the same load.

[Decoupling and target-impedance model](packages/sipi/pdn.md) · [Calculate DC voltage drop at a load](power-plane-drop.md)
