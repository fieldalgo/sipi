# Sampled network-band limits

[한국어](../../locales/ko/pages/packages/sipi/band.md) · [Saved execution](execution.md)

`NetworkBandDocument` saves a network source and explicit constraints on
`abs(S[output_port, input_port])`. This evaluates insertion, reflection, crosstalk
or mode conversion in the network's power-wave basis. It uses the existing port
reference loads at all other ports; it is not a loaded-voltage crosstalk ratio.

```python
from sipi.band import NetworkBandDocument, db_to_magnitude
from sipi.lumped import LumpedNetworkDocument

network = dict(kind='lumped-network',
    document=LumpedNetworkDocument([0, 1e8, 2e8], resistance=25).to_dict())
plan = NetworkBandDocument(network, limits=[dict(
    name='insertion', input_port='near', output_port='far',
    frequency_hz=[0, 2e8], minimum=db_to_magnitude(-3), maximum=None)])
result = NetworkBandDocument.loads(plan.dumps()).analyze()
assert result.passed
assert result.to_dict()['coverage'] == 'frequency-samples-only'
```

The exact `sipi.network-band/1` fields are `schema`, `network`, `basis` and
`limits`. Source kinds are `rlgc`, `touchstone`, `lumped-network`,
`transmission-line`, `volume-line`, `network-assembly` and `network-transform`,
with their existing strict documents and physical gates. Parsing never solves a
geometry field; RLGC/lumped validators may perform small network calculations.

`basis` is `single-ended` or an explicit `mixed-mode` conversion. The latter
requires four single-ended ports ordered near+/near-/far+/far-, with equal
reference impedance. Output order is d_near,d_far,c_near,c_far, with differential
reference 2Z and common reference Z/2. Port identities are not inferred from their
spelling; the caller must supply that physical order.

There are 1–64 limits, each with exactly these fields:

| Field | Meaning |
|---|---|
| `name` | Unique nonempty single-line label |
| `input_port`, `output_port` | Existing port names in the selected basis |
| `frequency_hz` | Two increasing endpoints both present exactly in the input grid |
| `minimum`, `maximum` | Inclusive finite nonnegative linear magnitude bounds, or null |

At least one bound is required. When both exist, minimum <= maximum. Bounds may
exceed one for externally supplied networks; an assessment does not declare that
network passive. Frequencies between the endpoints are selected from the stored
grid, including both endpoints. There is no interpolation, extrapolation, grid
refinement, continuous-band extremum or guarantee about unsampled resonances.

`db_to_magnitude(dB)` returns 10**(dB/20), rejecting nonfinite and unrepresentable
limits. For insertion loss <=3 dB use **minimum** 10**(-3/20); for return loss
>=20 dB use **maximum** 10**(-20/20) on reflection. Likewise use a maximum for
crosstalk or mode conversion. These are amplitude dB of power-normalized S;
unequal references do not turn them into raw voltage ratios.

Every check retains all selected frequencies, magnitudes and signed margins.
Margin is magnitude-minimum, maximum-magnitude, or their minimum when both bounds
exist. It passes only when every margin is nonnegative, with no hidden tolerance.
`failed_indices` uses the selected frequency array; `worst_index` selects its
first minimum-margin entry, including ties. Exact zero is a finite magnitude,
not a clipped dB floor. Overall margin is the minimum over all checks. Zero-bound
comparisons can fail on numerical roundoff; set an explicit appropriate bound.

`assess_band(LineNetwork, limits)` performs the same checks on an existing network.
Saved results also retain the original input and optional field extraction. The
shared execution adapter exports finite check data and reference/basis metadata.
Its `status='complete'` means calculation completed; `result.passed` separately
reports whether requirements were met. A violated limit is not a solver failure.

Validation uses a 25-ohm series resistor (S21=.8, S11=.2 at 50 ohms), directed
nonreciprocal examples, zero and exact-boundary cases, explicit mixed-mode ports,
assembly/transform/Touchstone replay and actual field-source composition. A
matched distortionless line is compared with exp(-alpha*length) and independent
scikit-rf 2.2.0 `DefinedGammaZ0` (1e-10 gates). No new field discretization is added;
existing mesh/domain, material and measurement validity limits still apply.

```sh
python -m pytest -q tests/sipi/test_band.py tests/sipi/test_network_document.py tests/sipi/test_network_assembly.py tests/sipi/test_lumped_network.py tests/sipi/test_execution.py
```

[Line-length boundary design](length_design.md) applies several sampled limits to a uniform RLGC length bracket.

## Version 2: default panel lines

Each nested `sipi.transmission-line/8` below may also be a [`sipi.transmission-line/9`](default_line.md#version-9-the-recovered-method-by-name), including one that names `volume-p1-recovered`; its recovery controls are written into the saved document and the line runs unchanged, bit-identical to the line alone. Older versions refuse /9 as they refuse /8.

Explicit `sipi.network-band/2` has the fields of version 1. Its source also
accepts a [`sipi.transmission-line/8`](default_line.md) document, or a
[`sipi.network-assembly/2`](network_assembly.md) or
[`sipi.network-transforms/3`](network_document.md) that contains one. The line
runs unchanged, so the assessed network and every sampled check equal those of
the line analyzed on its own, bit for bit. Version 1 is unchanged and refuses
these nested schemas with a `nested ... requires` message.

## Version 3: transmission-line/10

Explicit `sipi.network-band/3` is `sipi.network-band/2` that also admits a nested [`sipi.transmission-line/10`](default_line.md#version-10-per-face-roughness-between-two-grounds), and a nested `sipi.network-assembly/3` or `sipi.network-transforms/4` that contains one. A per-face stripline line runs unchanged, bit-identical to the line alone. Versions 1 and 2 keep refusing /10 with `nested transmission-line/10 requires circuit/3, network-assembly/3, network-transforms/4, network-band/3 or line-length-design/4`, so their saved documents and results do not change. A version-3 document without /10 is the version-2 document with only the schema name changed.

## Version 4: stored results (network-result)

Explicit `sipi.network-band/4` is `sipi.network-band/3` that also reads a `network-result` network: a stored network as Touchstone text (`touchstone`: `text`, `ports`, `port_names`) with its origin (`provenance`: `node`, `definition_sha256`, `request_id`, recorded and checked for form only). It is read exactly as a `touchstone` input, so results are bit-identical to the same document with that Touchstone network. It also nests network-assembly/4 and /5 and network-transforms/5. Versions 1 to 3 refuse it with `network-result requires circuit/4, network-assembly/5, network-transforms/5 or network-band/4`, so their documents and results do not change. The [project graph](project_graph.md#result-references-stage-1) writes these inputs from the current result of another node.

## Version 5: transmission-line/11

Explicit `sipi.network-band/5` is `sipi.network-band/4` that also admits a nested [`sipi.transmission-line/11`](default_line.md#version-11-per-face-roughness-on-a-microstrip), and a nested `sipi.network-assembly/6` or `sipi.network-transforms/6` that contains one. A per-face microstrip line runs unchanged, bit-identical to the line alone. Versions 1 to 4 keep refusing /11 with `nested transmission-line/11 requires circuit/5, network-assembly/6, network-transforms/6, network-band/5 or line-length-design/5`, so their saved documents and results do not change. A version-5 document without /11 is the version-4 document with only the schema name changed.

## Version 6: transmission-line/12

Explicit `sipi.network-band/6` is `sipi.network-band/5` that also admits a nested [`sipi.transmission-line/12`](default_line.md#version-12-corner-power-face-panels-on-a-microstrip), and a nested `sipi.network-assembly/7` or `sipi.network-transforms/7` that contains one. A microstrip with per-face metals on corner-power panels runs unchanged, bit-identical to the line alone. Versions 1 to 5 keep refusing /12 with `nested transmission-line/12 requires circuit/6, network-assembly/7, network-transforms/7, network-band/6 or line-length-design/6`, so their saved documents and results do not change. A version-6 document without /12 is the version-5 document with only the schema name changed.

## Version 7: transmission-line/13

Explicit `sipi.network-band/7` is `sipi.network-band/6` that also admits a nested [`sipi.transmission-line/13`](default_line.md#version-13-three-extrapolation-levels-on-a-microstrip), and a nested `sipi.network-assembly/8` or `sipi.network-transforms/8` that contains one. A microstrip with per-face metals on three-level corner-power panels runs unchanged, bit-identical to the line alone. Versions 1 to 6 keep refusing /13 with `nested transmission-line/13 requires circuit/7, network-assembly/8, network-transforms/8, network-band/7 or line-length-design/7`, so their saved documents and results do not change. A version-7 document without /13 is the version-6 document with only the schema name changed.

## Version 8: transmission-line/14

Explicit `sipi.network-band/8` is `sipi.network-band/7` that also admits a nested
[`sipi.transmission-line/14`](default_line.md#version-14-metal-bands-of-the-bottom-plane)
(and, where this container nests them, `sipi.network-assembly/9` or `sipi.network-transforms/9`
holding one); it runs unchanged. Versions 1 to 7 keep refusing /14 with `nested transmission-line/14 requires
circuit/8, network-assembly/9, network-transforms/9, network-band/8 or line-length-design/8`,
so their saved documents and results do not change.
