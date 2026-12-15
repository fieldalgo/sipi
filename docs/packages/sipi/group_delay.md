# Group delay

[한국어](../../locales/ko/pages/packages/sipi/group_delay.md) · [Uniform-line networks](network.md) · [Measured-versus-model comparison](network_comparison.md)

`group_delay(network, output_port, input_port, *, magnitude_floor=0.0,
reference_delay_s=0.0)` (also `LineNetwork.group_delay`) returns
τg = −dφ/dω of one stored S entry, in seconds, at the network's own
frequencies. Port names are those of the network's basis, so a mixed-mode
network gives Sdd, Scc, Sdc and Scd delays.

```python
import numpy as np
from sipi import rlgc_network

f = np.linspace(1e7, 2e9, 60)
line = rlgc_network(f, R=[[0.]], L=[[400e-9]], G=[[0.]], C=[[160e-12]],
                    length=0.25, names=['s'])          # 50 ohm, 8 ns/m
delay = line.group_delay('far:s', 'near:s')
assert np.allclose(delay.group_delay_s, 0.25*8e-9, rtol=1e-10)

from sipi import group_delay
assert np.array_equal(group_delay(line, 'far:s', 'near:s').group_delay_s, delay.group_delay_s)
```

`delay` is a `GroupDelay`: `frequency` [Hz], `group_delay_s` [s] (NaN where
undefined), `valid` (True where the magnitude exceeds `magnitude_floor`),
`unwrapped_phase_rad` [rad] after removing `reference_delay_s`, and the
`output_port` and `input_port`.

- **Unwrapping.** The phase is unwrapped along the stored samples, so adjacent
  samples must differ by less than π. `reference_delay_s` is removed first
  (S·exp(jωτref)) and added back to the result; it changes only the unwrapping,
  so a close estimate of the delay allows a grid coarser than π per step.
- **Differences.** Second-order finite differences on the possibly nonuniform
  ω grid: three-point central differences inside, three-point one-sided
  differences at the ends of each run of defined samples, and the plain
  difference for a run of two. A pure delay is exact on any grid; a first-order
  RC response converges as h² to τ/(1+(ωτ)²).
- **Undefined samples.** Where |S| ≤ `magnitude_floor` (default 0, so only
  exact zeros) the phase is undefined: `group_delay_s` and
  `unwrapped_phase_rad` are NaN there, `valid` is False, and the sample splits
  the runs. A run of a single sample is also NaN. Choose the floor from the
  measurement's noise level; no default threshold is implied.
- No smoothing, aperture averaging, interpolation or causality claim. Noisy
  measured phase gives noisy delay; compare on a common grid instead.

The [comparison document](network_comparison.md) offers `group_delay_s` as a
quantity, computed on the aligned samples of both networks.
