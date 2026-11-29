# Dual stripline: one trace in three dielectric layers

[한국어](../../locales/ko/pages/packages/sipi/dual_stripline.md)

A dual stripline has two signal layers between two reference planes:
plane / core / signal / prepreg / signal / core / plane. Traces on the two
signal layers are usually routed at right angles, so a cross-section of one
layer leaves the other layer's copper out and keeps all three dielectrics.
`dual_stripline` builds that section; `coupled_dual_stripline` places an
edge-coupled pair on the same layer. All lengths are metres.

- `lower_height`: bottom plane to the trace bottom face (lower core).
- `middle_height`: trace bottom face to the middle/upper interface,
  **including** copper (prepreg). `thickness` must be smaller than it.
- `upper_height`: interface to the top plane (upper core).

Layers are named `lower`, `middle`, `upper` with independent permittivities
and loss tangents; nothing is averaged. Both planes are grounded and the side
walls are insulating. The default box is `max(12 b, 4 w)` for plane spacing
`b` (widened to `4 (2 w + gap)` for the pair) under both box rules, as for
the other stripline families, and needs the same separate width check.
`top_width` gives a centred trapezoid; `gap` is between bottom edges, and the
pair names are `positive` (left) and `negative` (right).

For a trace on the upper signal layer, mirror the stack: pass the upper core
as `lower_height`, and its etched (wide) face as `width`, because that face
now points down. With equal `middle` and `upper` materials the section is the
two-layer `layered_stripline` with `upper_height = middle_height +
upper_height`; with one material everywhere it is `offset_stripline`.

```python
from sipi import CrossSectionDocument, coupled_dual_stripline, dual_stripline

stack = dict(lower_height=.2e-3, middle_height=.15e-3, upper_height=.25e-3,
             lower_eps_r=3.5, middle_eps_r=4.2, upper_eps_r=3.8,
             lower_tan_delta=.005, middle_tan_delta=.02, upper_tan_delta=.01,
             thickness=18e-6)
mesh = dict(edge_size=5e-6, far_size=.1e-3, grade=.2)
single = dual_stripline(width=.15e-3, **stack)
pair = coupled_dual_stripline(width=.15e-3, gap=.15e-3, **stack)
document = CrossSectionDocument(pair, mesh=mesh)
assert CrossSectionDocument.loads(document.dumps()).dumps() == document.dumps()
print(single.analyze(**mesh).z0, pair.analyze(**mesh).even_odd()['z_diff'])
```

Both templates are in the template catalog: `TemplateSectionDocument` (/1
and /2), impedance studies and design goals accept them with `z0` for the
single trace and `z_diff` or `z_diff_forward` for the pair. A fixed plane
spacing constraint (`fixed_plane_spacing_m`) applies to two-layer striplines
only and is refused here.

## Validation

`tests/sipi/test_dual_stripline.py` checks:

- the zero-thickness centred strip in one material against Cohn's conformal
  map (Z0 50.216 Ω): errors 0.98 %, 0.24 %, 0.057 % on three refinements,
  decreasing, with the last at most 0.5 %; `eps_eff` equals `eps_r` to 1e-12;
- equal `middle`/`upper` materials against `layered_stripline` and
  `coupled_layered_stripline`, and one material against `offset_stripline`
  and `coupled_stripline`: largest normalized C, C_loss, C0 difference
  1.8e-4 (gate 1e-3);
- C, C_loss and C0 of the pair against an independent scikit-fem assembly
  with materials assigned from prescribed heights: at most 7.3e-15 (gate 1e-10);
- symmetric, positive definite C, C0, C_loss, L; even and odd `eps_eff`
  between the lowest and highest permittivity; uniform-material invariants;
- geometry, JSON round trips, equal boxes under v1 and v2, input rejection.

These checks do not establish absolute accuracy for thin layers, resin-rich
or glass-weave effects, or copper roughness.
