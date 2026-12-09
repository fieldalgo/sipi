# Length boundaries from an extracted cross-section

[한국어](../../locales/ko/pages/packages/sipi/extracted_length.md) · [Length brackets](length_design.md) · [Face-metal lines](face_line.md)

`sipi.line-length-design/2` connects a saved cross-section line to the existing
sampled-band length search. It extracts the entire declared frequency grid once,
then holds R/L/G/C fixed while varying length. It accepts a `transmission-line`
source using line/1–5 or a `volume-line` source using volume-line/1. The nested
line's `length_m` must be zero. Version 1 remains the default explicit-RLGC contract.

```python
from sipi import CrossSectionDocument, stripline
from sipi.line_model import TransmissionLineDocument
from sipi.length_design import LineLengthDesignDocument

cross = CrossSectionDocument(stripline(width=.5e-3, plane_spacing=1e-3,
    thickness=35e-6, eps_r=4., tan_delta=.02, box_width=4e-3),
    mesh=dict(edge_size=2.5e-6, far_size=.1e-3, grade=.05))
line = TransmissionLineDocument(cross, [1e9, 2e9], materials={},
    conductor=dict(kind='perfect'), length=0.)
plan = LineLengthDesignDocument(dict(kind='transmission-line', document=line.to_dict()),
    limits=[dict(name='insertion', input_port='near:signal', output_port='far:signal',
                 frequency_hz=[1e9, 2e9], minimum=.7, maximum=None)],
    bounds=[0., 2.], tolerance=1e-5, max_evaluations=32,
    schema='sipi.line-length-design/2')
result = LineLengthDesignDocument.loads(plan.dumps()).solve()
assert result.feasible.passed and not result.infeasible.passed
assert result.infeasible_length_m-result.feasible_length_m <= 1e-5
ledger = result.to_dict()['source_evaluation']
assert ledger['field_extractions'] == 1
assert ledger['evaluations'] == 1+len(result.history) <= 32
assert ledger['resolved_network']['length_m'] == 0.
```

The example uses perfect conductors and dielectric loss. Surface, boundary-metal,
face-metal and volume conductor inputs retain their original skin-depth, material,
mesh, flux and supported-frequency gates. Normalization solves no fields. The
source frequency order, conductor/port names and common real reference are retained;
mixed-mode conversion occurs after each length network is constructed.

The saved budget is 3–10000: **one attempted extraction job plus every attempted
length-network evaluation**, including a failed attempt. An extraction job can
contain many internal field solves; this budget is not a limit on their count,
runtime or memory. The caller's `execute_saved` budget is checked before extraction.
No new field solve is performed at a midpoint or accepted endpoint.

On success, `source_evaluation` retains `phase='complete'`, `field_extractions`,
`length_evaluations`, total `evaluations` and a detached complete `resolved_network`
RLGC source. Original geometry/material input remains in the canonical request;
the Python result also retains `extraction`. The resolved source can be replayed
through version 1. This snapshot reproduces sampled matrices, not the original
field convergence evidence.

`LengthGoalError.source_evaluation` and the shared execution error retain the same
ledger on failure, with phase `extraction`, `network`, `bracket`, `budget` or
`resolution`. A failed extraction has no fabricated resolved model. Later failures
keep the extracted matrices, completed history, failed length when applicable and
underlying exception type. No incomplete bracket is returned as an accepted result.
Version-1 results/errors retain their existing shape without this extra ledger.

Only a feasible lower/infeasible upper bracket is supported. All constraints apply
at declared frequency samples. Bisection finds one boundary; it does not certify a
global maximum, monotonicity, continuous-band performance, measured accuracy or
manufacturing yield. The original field source still needs independent mesh and
outer-boundary convergence evidence; repeated length algebra does not improve it.

Related tests exercise actual scalar face-metal, coupled mixed-mode and volume
extractions, one extraction per request, exact resolved replay, strict nested
input, budget and failure accounting. Independent scikit-rf 2.2.0 endpoint S agrees
within absolute 1e-10; an independent scalar root lies within the accepted bracket
of width at most 1e-5 m. That comparison validates the network search on the same
extracted matrices, not the physical accuracy of those matrices. The previous
distortionless analytical limit and field-source convergence tests remain separate.

```sh
python -m pytest -q tests/sipi/test_extracted_length_design.py tests/sipi/test_length_design.py tests/sipi/test_band.py tests/sipi/test_execution.py
```

## Version 3: default panel lines

Each nested `sipi.transmission-line/8` below may also be a [`sipi.transmission-line/9`](default_line.md#version-9-the-recovered-method-by-name), including one that names `volume-p1-recovered`; its recovery controls are written into the saved document and the line runs unchanged, bit-identical to the line alone. Older versions refuse /9 as they refuse /8.

Explicit `sipi.line-length-design/3` is version 2 whose zero-length source may
also be a [`sipi.transmission-line/8`](default_line.md) document. Its band is
normalized as `sipi.network-band/2`. The line is extracted once, unchanged, so
the resolved R/L/G/C are bit-identical to the line analyzed on its own, and the
length bracket equals version 1 run on that resolved RLGC. Version 2 is
unchanged and refuses transmission-line/8 with
`nested transmission-line/8 requires ...`.

```sh
python -m pytest -q tests/sipi/test_default_line_containers.py
```

## Version 4: transmission-line/10

Explicit `sipi.line-length-design/4` is `sipi.line-length-design/3` that also admits a nested [`sipi.transmission-line/10`](default_line.md#version-10-per-face-roughness-between-two-grounds) as the zero-length source, extracted once. A per-face stripline line runs unchanged, bit-identical to the line alone. Versions 2 and 3 keep refusing /10 with `nested transmission-line/10 requires circuit/3, network-assembly/3, network-transforms/4, network-band/3 or line-length-design/4`, so their saved documents and results do not change. A version-4 document without /10 is the version-3 document with only the schema name changed.

## Version 5: transmission-line/11

Explicit `sipi.line-length-design/5` is `sipi.line-length-design/4` that also admits a nested [`sipi.transmission-line/11`](default_line.md#version-11-per-face-roughness-on-a-microstrip) as the zero-length source, extracted once and validated as `sipi.network-band/5`. A per-face microstrip line runs unchanged, bit-identical to the line alone. Versions 2 to 4 keep refusing /11 with `nested transmission-line/11 requires circuit/5, network-assembly/6, network-transforms/6, network-band/5 or line-length-design/5`, so their saved documents and results do not change. A version-5 document without /11 is the version-4 document with only the schema name changed.

## Version 6: transmission-line/12

Explicit `sipi.line-length-design/6` is `sipi.line-length-design/5` that also admits a nested [`sipi.transmission-line/12`](default_line.md#version-12-corner-power-face-panels-on-a-microstrip) as the zero-length source, extracted once and validated as `sipi.network-band/6`. A microstrip with per-face metals on corner-power panels runs unchanged, bit-identical to the line alone. Versions 2 to 5 keep refusing /12 with `nested transmission-line/12 requires circuit/6, network-assembly/7, network-transforms/7, network-band/6 or line-length-design/6`, so their saved documents and results do not change. A version-6 document without /12 is the version-5 document with only the schema name changed.

## Version 7: transmission-line/13

Explicit `sipi.line-length-design/7` is `sipi.line-length-design/6` that also admits a nested [`sipi.transmission-line/13`](default_line.md#version-13-three-extrapolation-levels-on-a-microstrip) as the zero-length source, extracted once and validated as `sipi.network-band/7`. A microstrip with per-face metals on three-level corner-power panels runs unchanged, bit-identical to the line alone. Versions 2 to 6 keep refusing /13 with `nested transmission-line/13 requires circuit/7, network-assembly/8, network-transforms/8, network-band/7 or line-length-design/7`, so their saved documents and results do not change. A version-7 document without /13 is the version-6 document with only the schema name changed.

## Version 8: transmission-line/14

Explicit `sipi.line-length-design/8` is `sipi.line-length-design/7` that also admits a nested
[`sipi.transmission-line/14`](default_line.md#version-14-metal-bands-of-the-bottom-plane)
(and, where this container nests them, `sipi.network-assembly/9` or `sipi.network-transforms/9`
holding one); it runs unchanged. Versions 1 to 7 keep refusing /14 with `nested transmission-line/14 requires
circuit/8, network-assembly/9, network-transforms/9, network-band/8 or line-length-design/8`,
so their saved documents and results do not change.
