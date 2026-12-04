# From supply to load

[한국어](power-path.ko.md)

An IC changes the current it draws from a rail. How much supply-impedance variation can it tolerate before the voltage moves too far?

## Turn the voltage budget into an impedance

On a 1 V rail with an allowed excursion of 5%, the voltage budget is 50 mV. For a 2 A current step, dividing 50 mV by 2 A gives a target of **25 mΩ**. If the same rail must supply a 4 A step, the target drops to **12.5 mΩ**. Try predicting whether more or fewer frequencies will pass before changing the current in the [power-rail calculation](../power-target.md).

## Check the impedance at the load

For a sinusoidal load-current component at frequency *f*, the size of the voltage response is |Z(f)| times the current magnitude. Use the load port for that impedance. Plane geometry, the regulator and the decoupling capacitors all contribute. A capacitor’s connection inductance also affects the response, so its nominal capacitance alone does not determine the impedance at high frequencies.

![Default 25 mΩ example with the first above-target band selected at the IC](../figures/pdn-target-en.png)

## Read the highlighted band

Use the default 2 A example and select the first band below the plane drawing. The highlighted region runs from 187.6 kHz to 3.751 MHz at the IC. Its ends are sampled frequencies. A more finely sampled sweep can locate a crossing more precisely. Change only one capacitor parameter and calculate again to see how the response changes at this same port.

If your question is the steady voltage lost between a regulator and its loads, continue with the [DC plane-drop exercise](../power-plane-drop.md).
