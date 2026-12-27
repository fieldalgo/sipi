# Decoupling capacitor selection (experimental)

[한국어](../../locales/ko/pages/packages/sipi/decap_selection.md) · [Power distribution network](pdn.md) · [Saved execution](execution.md)

`sipi.decap_selection` picks decoupling capacitors from a small parts list so
that the impedance a load sees stays at or below a target at every evaluation
frequency. It tries every combination (exhaustive search) and ranks them by
fewest parts, then lowest cost, then the largest headroom. Its saved input is
`sipi.decap-selection/1`, run with `sipi validate` and `sipi run`. It is
**experimental**: not exported from `sipi`, and its names, limits and schema may
change.

```python
import numpy as np
from sipi.decap_selection import DecapPart, select_decaps
from sipi.pdn import Decap, Vrm, target_impedance

target = target_impedance(1.0, 0.03, 1.2)   # 1.0 V rail, 3 % ripple, 1.2 A step: 25 mOhm
frequency = np.geomspace(1e4, 2e7, 121)
parts = [
    DecapPart("100u", Decap(100e-6, esr=5e-3, esl=1.5e-9, mounting_inductance=0.5e-9), 4, cost=0.30),
    DecapPart("10u", Decap(10e-6, esr=3e-3, esl=0.5e-9, mounting_inductance=0.4e-9), 8, cost=0.05),
    DecapPart("1u", Decap(1e-6, esr=8e-3, esl=0.4e-9, mounting_inductance=0.4e-9), 8, cost=0.02),
    DecapPart("100n", Decap(100e-9, esr=20e-3, esl=0.35e-9, mounting_inductance=0.4e-9), 8, cost=0.01),
]
result = select_decaps(frequency, target, parts, max_parts=12, vrm=Vrm(1e-3, 20e-9),
                       plane_capacitance=5e-9)
print(result.status, dict(zip(result.part_names, result.counts)))
print(f"{result.parts} parts, cost {result.cost:.2f}, margin {result.margin:.3f} "
      f"at {result.frequency_at_margin / 1e6:.3f} MHz, {result.combinations} combinations")
```

It prints `selected {'100u': 3, '10u': 3, '1u': 1, '100n': 0}` and
`7 parts, cost 1.07, margin 0.997 at 0.063 MHz, 1385 combinations`: seven
parts meet 25 mΩ, and the worst point is the anti-resonance of the
regulator's inductance with the bulk capacitors near 63 kHz. With a 20 mΩ target
no combination of at most 12 parts meets it; the result is then `none` with the
closest combination and its margin.

## Model

One node between the planes, with parallel branches to the other plane:

- an optional regulator, `sipi.pdn.Vrm`: R + jωL;
- an optional plane capacitance C_p: 1/(jωC_p);
- capacitors already on the board (`fixed`), each a `sipi.pdn.Decap` with a count;
- candidate parts i = 1..K, each a `Decap` placed n_i = 0..`max_count` times.

Z(f) = 1 / (Y_vrm + Y_plane + Σ m_j/Z_j + Σ n_i/Z_i), with
Z_i = ESR + jω(ESL + mounting inductance) + 1/(jωC), the same branch as
[`sipi.pdn`](pdn.md#model). A combination with no branch at all has Z = ∞.

Everything sits at one point: spreading inductance of the planes, the
placement of each capacitor and the coupling between planes are not modelled.
To check a choice on a real plane pair, put the chosen parts at ports of a
[`sipi.pdn/1`](pdn.md) document.

## Target and ranking

The constraint is |Z(f)| ≤ Z_target(f) at every evaluation frequency. Z_target
is one value in Ω or a table of (frequency, impedance) points, interpolated
linearly in log f and log Z; the band must lie inside the table. Only the
samples are judged (`"coverage": "frequency-samples-only"`): a peak between two
samples is not seen, so give enough points around the anti-resonances.

The margin of a combination is max_f |Z(f)|/Z_target(f); it meets the target
when the margin is ≤ 1. Every combination with Σ n_i ≤ `max_parts` is evaluated
and they are ranked in this order:

1. fewest parts, Σ n_i;
2. lowest total cost, Σ n_i·cost_i, when every part has a cost (a cost on only
   some parts is refused);
3. smallest margin;
4. tie-break: the count vector (n_1, …, n_K) in parts-list order that is
   lexicographically smallest. Between two identical parts, the later one in the
   list is placed.

When no combination meets the target, the status is `none` and the closest
combination is reported: smallest margin, then fewest parts, lowest cost and
the same tie-break. The same input gives the same combination on one platform;
every sum is taken in a fixed order and the ranking compares exact values.

A search holds at most 16 parts, 64 of one part, 64 parts in a combination,
2000 frequencies, 1,000,000 combinations, and 5×10⁸ combinations × frequencies ×
(parts + 1). A larger search is refused before anything is evaluated.
`sipi.decap_selection.decap_combinations` gives the number of combinations.

## Saved document `sipi.decap-selection/1`

Exactly these fields, all required:

| Field | Content |
|---|---|
| `schema` | `"sipi.decap-selection/1"` |
| `frequency` | `start_hz`, `stop_hz`, `points`: log-spaced, both ends included; one frequency when start equals stop (`points` 1) |
| `target` | `{"impedance_ohms": z}` or `{"table": [{"frequency_hz", "impedance_ohms"}, ...]}` (2..1000 points) |
| `vrm` | `null` or `resistance_ohms`, `inductance_h` |
| `plane_capacitance_f` | ≥ 0; 0 leaves it out |
| `fixed` | list of `name`, `capacitance_f`, `esr_ohms`, `esl_h`, `mounting_inductance_h`, `count` |
| `parts` | list of `name`, `capacitance_f`, `esr_ohms`, `esl_h`, `mounting_inductance_h`, `max_count`, `cost` (a number ≥ 0 for every part, or `null` for every part) |
| `search` | `max_parts` |

```json
{
  "schema": "sipi.decap-selection/1",
  "frequency": {"start_hz": 1e4, "stop_hz": 2e7, "points": 121},
  "target": {"impedance_ohms": 0.025},
  "vrm": {"resistance_ohms": 0.001, "inductance_h": 2e-8},
  "plane_capacitance_f": 5e-9,
  "fixed": [],
  "parts": [
    {"name": "10u", "capacitance_f": 1e-5, "esr_ohms": 0.003, "esl_h": 5e-10,
     "mounting_inductance_h": 4e-10, "max_count": 8, "cost": 0.05}
  ],
  "search": {"max_parts": 12}
}
```

```text
sipi validate decaps.json
sipi run decaps.json --output decaps-result.json
```

The result (`execution.result` of the receipt) has `status` (`selected` or
`none`), `selection` (or `closest` when the status is `none`) with the `counts`
per part, `parts`, `cost` (`null` without costs), `margin`,
`frequency_at_margin_hz` and `impedance_ohms` (|Z| at every frequency), and
`ranking` (the rule above in words), `combinations`, `coverage`, `frequency_hz`
and `target_ohms`. An infinite |Z| or margin is `null`.

## Validation (`tests/sipi/test_decap_selection.py`)

- |Z(f)| against the closed forms to 10⁻¹² relative: one capacitor
  (√(ESR² + (ωL − 1/(ωC))²)), n identical capacitors (that value / n), a regulator in
  parallel with the plane capacitance ((R + jωL)/(1 − ω²LC + jωRC)), and two different
  capacitors in parallel with their anti-resonance in the band. At the series resonance the
  impedance is the ESR (10⁻⁹).
- The chosen combination against a pure-Python enumeration that does not use SIPI, on 40
  random parts lists: the same counts, and the margin to 10⁻¹².
- The ranking cases: fewest parts first, cost before margin, the tie-break between identical
  parts, `none` with the closest combination, a combination with no branch, and the
  regulator alone meeting the target.
- The saved document: round trip, the same result as the Python call, and two `sipi run`
  results that are byte for byte the same.

The pre-registered study of 306 cases (V1–V5) is kept with the research records.

## Limits

- One lumped node; no placement, via inductance or plane spreading inductance, and no
  coupling between several planes.
- The regulator is a linear output impedance.
- Only the frequency samples are judged.
- In the web app, the power module's **Decoupling capacitor selection** panel builds and runs
  this document through the same engine call; its browser result agrees with `sipi run`
  within 1e-9 relative or 1e-12 absolute and chooses the same parts
  ([power delivery](../../../workbench/POWER.md#decoupling-capacitor-selection)).
