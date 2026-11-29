# Microstrip over a cut-out inner plane

[한국어](../../locales/ko/pages/packages/sipi/cutout_reference_microstrip.md)

On thin outer dielectrics a wide RF trace, or a pad that must match a trace,
is often referenced to a deeper plane: the first inner plane (L2) is cut out
under the trace and the next plane (L3) becomes the reference.
`cutout_reference_microstrip` builds that section. All lengths are metres.

- The bottom boundary is the deeper plane (L3).
- `lower_height`: L3 to the bottom face of the inner plane (L2).
- `upper_height`: L2 bottom face to the trace bottom, **including** the L2
  copper, so `plane_thickness` must be smaller than it.
- `cutout_width`: the centred opening in L2. The remaining L2 copper is two
  grounded strips, `plane_left` and `plane_right`, each `plane_width` wide and
  `plane_thickness` thick (0 gives zero-thickness strips).
- Layers `lower` and `upper` have independent permittivities and loss
  tangents; the trace has `thickness` and an optional centred `top_width`.

The top and sides are open. The default box is the `layered_microstrip` box
widened to `cutout_width + 2 plane_width + 4 h` (h = both heights), and both
terms are ×4 under box rule v2 with the air. `plane_width` is a physical
truncation of L2 and, like the open box, needs its own convergence check.

A cutout edge cannot be placed exactly on a trace edge in floating point (a
strip is stored as centre and width), and the mesher refuses edges closer than
1e-9 of the box diagonal. So a `cutout_width` equal to `width` or `top_width`
to within that distance is refused with a `ValueError`; widen or narrow it by
a resolvable amount (1 nm is enough at these sizes). The same holds for the
strips' outer edge, at `cutout_width/2 + plane_width` from the centre: for
example `width` 0.3 mm with `cutout_width` and `plane_width` 0.1 mm puts it
under the trace edge and is refused before meshing; the message names the edge
and the distance to change by.

As the cutout widens the section approaches `layered_microstrip` (L3
reference); as it narrows it approaches a microstrip referenced to L2.

```python
from sipi import CrossSectionDocument, cutout_reference_microstrip

section = cutout_reference_microstrip(
    width=.3e-3, cutout_width=.6e-3, plane_width=1e-3,
    lower_height=.1e-3, upper_height=.1e-3, lower_eps_r=3.6, upper_eps_r=3.9,
    thickness=18e-6, plane_thickness=18e-6, lower_tan_delta=.01, upper_tan_delta=.02,
)
mesh = dict(edge_size=4e-6, far_size=.4e-3, grade=.2)
document = CrossSectionDocument(section, mesh=mesh)
assert CrossSectionDocument.loads(document.dumps()).dumps() == document.dumps()
print(section.analyze(**mesh).z0)
```

The template is in the template catalog: `TemplateSectionDocument` (/1 and
/2), impedance studies with `z0` and design goals, for example with
`cutout_width` as the goal variable.

## Validation

`tests/sipi/test_cutout_reference_microstrip.py` checks, on one explicit box
(320 h wide, 160 h of air) and one material (εr 3.6, w 0.3 mm, h 0.1 + 0.1 mm):

- a 12 mm cutout against `layered_microstrip`: Z0 differs by 0.059 %,
  `eps_eff` by 0.019 % (gate 0.2 %);
- the same against the Hammerstad–Jensen closed form (62.93 Ω, 2.7354):
  `eps_eff` 0.069 % and 0.058 % on two meshes (gate 0.3 %), Z0 0.72 % then
  0.34 % on halving every mesh size, decreasing, with the finer at most 0.5 %;
- a 20 µm cutout with 15 mm strips against a microstrip on the 0.1 mm upper
  layer: Z0 differs by 0.10 % (gate 0.5 %);
- Z0 rising with cutout width: 40.81 Ω (20 µm), 58.11, 62.02, 62.42 Ω
  (0.5, 1, 2 mm), 62.47 Ω (12 mm);
- geometry, default boxes under v1 and v2, JSON round trips, document,
  study and goal inputs, and input rejection, including the cutout-edge rule.

These checks do not establish the effect of a finite cutout length,
stitching vias, or anything three-dimensional such as a pad transition.
