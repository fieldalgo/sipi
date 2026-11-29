# Measured-versus-model network comparison

[한국어](../../locales/ko/pages/packages/sipi/network_comparison.md) · [Saved execution](execution.md) · [Touchstone input](touchstone.md)

`NetworkComparisonDocument` (`sipi.network-comparison/1`) saves how a measured
S-parameter set and a model network were matched and compared. Port pairs,
reference impedances, removed port delays, the frequency grid, interpolation,
the output basis, the compared quantities and any limits are all stored, so a
saved comparison can be replayed and reviewed. Nothing is inferred: unpaired
ports, unequal references without an explicit renormalization, extrapolation
and undefined dB or phase values are rejected. `compare_networks` remains the
small in-memory helper; this document is the saved, reviewable form.

```python
import hashlib
from sipi import rlgc_network
from sipi.network_comparison import NetworkComparisonDocument

frequency = [1e8, 5e8, 1e9, 2e9]
line = dict(L=[[400e-9]], C=[[160e-12]], R=[[2.0]], G=[[0.0]])   # 50 ohm, 8 ns/m
model = dict(kind='rlgc', frequency_hz=frequency, length_m=0.10,
             reference_ohms=50.0, names=['sig'], **line)
# Stand-in for a coupon file: the same line, 20 mm longer.
text = rlgc_network(frequency, length=0.12, names=['sig'], **line).touchstone()
measured = dict(kind='touchstone', text=text, ports=2, port_names=['P1', 'P2'])

doc = NetworkComparisonDocument(
    measured, model,
    provenance=dict(label='coupon A, synthetic', file_name='coupon_a.s2p',
                    sha256=hashlib.sha256(text.encode()).hexdigest()),
    ports=[dict(measured='P1', model='near:sig'), dict(measured='P2', model='far:sig')],
    reference=dict(kind='require-equal'),
    port_delay_s=dict(measured_s=[8e-9*0.02/2]*2, model_s=[0.0, 0.0]),
    frequency=dict(grid='model', interpolation='none', outside='reject'),
    quantities=[dict(name='S21 dB', kind='magnitude_db', output_port='far:sig',
                     input_port='near:sig', limit=0.05),
                dict(name='S21 phase', kind='phase_deg', output_port='far:sig',
                     input_port='near:sig', limit=1.0)],
    bands=[dict(name='to 1 GHz', frequency_hz=[0, 1e9])])
result = NetworkComparisonDocument.loads(doc.dumps()).analyze().to_dict()
assert result['passed']
```

Without `port_delay_s` the phase difference grows as ω·τ·Δℓ (here 8 ns/m ×
20 mm), which is how a length difference shows up; with the delay removed, only
the extra loss of the longer coupon remains in the dB difference.
`sipi validate` and `sipi run` accept the saved document like any other input.

## Fields

- `measured.network`: sample data, `touchstone` (strict reader, explicit port
  count and names), `rlgc` or `lumped-network`.
- `measured.provenance`: `label` (required); optional single-line `file_name`,
  `instrument`, `date`, multi-line `notes`, and `sha256`, which must be the
  SHA-256 of the UTF-8 Touchstone text. The result always records `text_sha256`
  for Touchstone input.
- `model`: any network the circuit containers accept (`rlgc`, `touchstone`,
  `lumped-network`, `transmission-line` including /8 and /9, `volume-line`,
  `network-assembly` including /2, `network-transform` including /3), or
  `execution-receipt` with a complete `sipi.execution-receipt/1` whose
  `execution.result.network` is used without recomputation. The receipt's
  `input_sha256` and `request_id` must match its input and controls; the result
  records `model_receipt_request_id`.
- `ports`: one `{measured, model}` pair for every port of both networks, each
  used once. Output order follows the pairs; output names are the model names.
- `reference`: `require-equal` (the paired references must be identical) or
  `renormalize` with `reference_ohms` (scalar or one per pair); both networks are
  renormalized with `LineNetwork.renormalized`.
- `port_delay_s`: `null`, or `measured_s` and `model_s` with one delay per pair.
  Removal multiplies S_ij by exp(jω(τ_i + τ_j)), like a port extension, before
  frequency alignment.
- `frequency`: `grid` is `model` or `measured`; `interpolation` is `none`
  (exact sample match) or `linear` (real and imaginary parts against Hz, inside
  the other network's range only); `outside` is `reject` or `drop` for grid
  points the other network cannot supply. Dropped points are listed in the
  result. An intersection of sample sets is `interpolation: none` with
  `outside: drop`. No extrapolation is ever performed.
- `basis`: `single-ended`, or `mixed-mode` with four pairs ordered near+, near−,
  far+, far− and one common reference; ports become `d_near`, `d_far`,
  `c_near`, `c_far` (Sdd, Scc, Sdc, Scd follow from the port choice).
- `quantities` (1–64): `name`, `kind`, `output_port`, `input_port`, `limit`.
  `complex` compares S directly (|ΔS|); `magnitude_db` compares 20·log10|S| (dB);
  `phase_deg` compares the phase, wrapped to [−180°, 180°). `limit` (or `null`)
  bounds the absolute difference at every aligned sample. dB and phase are
  rejected where either S is exactly zero. `group_delay_s` compares
  [group delay](group_delay.md) in seconds, computed on each aligned network,
  and needs an explicit `magnitude_floor` (0 marks only exact zeros). Samples
  where either delay is undefined are `null` in the lists, listed in
  `undefined_frequency_hz`, and left out of summaries and limits
  (`defined_samples` counts the rest); a quantity or band with no defined
  sample is rejected. Delay removal and the frequency grid act before it.
- `bands` (0–16): named inclusive ranges for summaries; each must contain at
  least one aligned sample.

## Result

Differences are model minus measured. Per quantity: measured and model values,
`difference`, `abs_difference`, `max_abs_difference`, `rms_difference`,
`worst_frequency_hz`, band summaries and, with a limit, `passed` and
`minimum_margin`. The top-level `passed` is `null` when no quantity has a limit.
`diagnostics` gives, for each aligned network, the largest singular value of S,
the number of samples where it exceeds one and the largest |S − Sᵀ|, as raw
values: no passivity or reciprocity tolerance is applied and no judgement is
made. `coverage` is `aligned-frequency-samples-only`.

The comparison does not fit, de-embed fixtures (use
[network transformations](network_document.md)), estimate measurement
uncertainty or establish causality. Measurement files are not included in the
repository; tests use synthetic networks.
