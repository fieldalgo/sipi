# 10. Connect a capacitor, line and receiver pad

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/10-cascading-a-channel.md)

<a id="cascading-a-channel-with-lumped-parts"></a>
<a id="10-cascading-a-channel-with-lumped-parts"></a>

[Tutorials](README.md) · Previous: [9. Mixed mode and crosstalk](09-mixed-mode-and-crosstalk.md) ·
Next: [11. Calculate a clock waveform](11-periodic-response.md)

Add an AC-coupling capacitor and a receiver pad to the 0.1 m line from
[tutorial 7](07-line-s-parameters.md), then compare the complete channel's
insertion and return loss with the line alone. The example builds all three
parts below; the result is a two-port channel named `input` and `output` that
you can save and run again.

A network assembly joins networks port by port. The same approach also
accepts Touchstone data and ideal junctions, so a saved line can become one
part of a larger channel.

## The parts

An AC-coupling capacitor with its series resistance and inductance, the 0.1 m
microstrip of [tutorial 7](07-line-s-parameters.md), and a 0.3 pF shunt
capacitance for a receiver pad. All parts must use the same frequencies:

```python
import numpy as np
from sipi import (CrossSectionDocument, LumpedNetworkDocument,
                  NetworkAssemblyDocument, microstrip)
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.dielectric import WidebandDielectric

frequency = [0.5e9, 1e9, 2e9, 5e9, 10e9]
line = DefaultPanelTransmissionLineDocument(
    CrossSectionDocument(microstrip(width=0.35e-3, substrate_height=0.2e-3,
                                    eps_r=4.3, thickness=35e-6)),
    frequency,
    materials={"substrate": WidebandDielectric(eps_ref=4.3, tan_delta_ref=0.02,
                                               reference_hz=1e9)},
    conductor=dict(kind="surface", conductivity=5.8e7, ground_thickness=35e-6,
                   relative_permeability=1.0, roughness=dict(kind="smooth")),
    length=0.1)
capacitor = LumpedNetworkDocument(frequency, resistance=0.05, inductance=0.5e-9,
                                  capacitance=100e-9, placement="series",
                                  port_names=("in", "out"))
pad = LumpedNetworkDocument(frequency, capacitance=0.3e-12, placement="shunt",
                            port_names=("a", "b"))
```

## Join them

Start from the capacitor and add one network per connection. Each pair in
`ports` joins a port of what has been built so far to a port of the new part;
`port_names` names the remaining outer ports:

```python
channel = NetworkAssemblyDocument(
    dict(kind="lumped-network", document=capacitor.to_dict()),
    connections=[
        dict(network=dict(kind="transmission-line", document=line.to_dict()),
             ports=[["out", "near:signal"]]),
        dict(network=dict(kind="lumped-network", document=pad.to_dict()),
             ports=[["far:signal", "a"]], port_names=["input", "output"]),
    ],
    schema="sipi.network-assembly/2")
result = channel.analyze()
line_alone = result.source_networks[1]
db = lambda x: -20 * np.log10(abs(x))
for k, f in enumerate(frequency):
    print(f"{f / 1e9:4.1f} GHz  line {db(line_alone.s[k, 1, 0]):5.2f} dB  "
          f"channel {db(result.network.s[k, 1, 0]):5.2f} dB  "
          f"channel return loss {db(result.network.s[k, 0, 0]):5.1f} dB")
assert result.network.port_names == ("input", "output")
```

Version 2 of the assembly (`sipi.network-assembly/2`) is the one that accepts a
`sipi.transmission-line/8` line. At 10 GHz the line alone loses about 3.4 dB and
the channel about 4.6 dB: the capacitor's inductance and the pad capacitance
add mismatch, visible in the return loss falling to about 10 dB.

Connected ports must have the same reference impedance and frequency grid;
the assembly does not renormalize or interpolate them. The saved text
`channel.dumps()` runs with `sipi run` as in [tutorial 5](05-saved-inputs-and-receipts.md).
To drive the channel from sources into loads, put it in a saved circuit
(`sipi.circuit/2`); to terminate or renormalize ports, use a network
transformation ([network assembly](../network_assembly.md),
[lumped networks](../lumped_network.md), [circuits](../circuit_document.md)).
