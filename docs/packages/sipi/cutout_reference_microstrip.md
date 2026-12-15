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
widened to `cutout_width + 2 plane_width + 4 h` (h = the sum of both heights), and both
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

## Conductor loss: ground modes

The inner-plane strips sit at `lower_height` in a box sized for the whole
stack, so box width / strip height is about 200 at the default (v2) box with
0.2/0.3 mm layers, against 80 for `layered_microstrip` in the same box. The
panel solver needs the bottom-ground current from M and 2M Fourier modes to
agree to 1e-10, and that series converges more slowly as the ratio grows. The
default panel controls of a `sipi.transmission-line/8` line therefore take
`ground_modes` = next power of two at least 5 × that ratio, from 512 to 4096
([default panel lines](default_line.md)): 1024 here, so the default loss line
completes. Measured on this template (one frequency, one thread):

| lower / upper (mm) | ratio | default `ground_modes` | result |
|---|---:|---:|---|
| 0.2 / 0.3 | 200 | 1024 | complete, 11.6 s |
| 0.15 / 0.35 | 267 | 2048 | complete, 11.9 s |
| 0.1 / 0.4 | 400 | 2048 | complete, 15.1 s |
| 0.07 / 0.43 | 571 | 4096 | complete, 16.0 s |
| 0.05 / 0.45 | 800 | 4096 | complete, 18.8 s |
| 0.03 / 0.47 | 1333 | 4096 | complete, 27.8 s |
| 0.02 / 0.48 and thinner | ≥ 2000 | 4096 | refused |

C0 and the current Gram matrices at 1024, 2048 and 4096 modes agree to 1e-16.
Past the 4096 maximum the line is refused in `analyze()` with a
`PanelCurrentError` (a `ValueError`), and `execute_saved` and `sipi run` record
a failed receipt:

```text
ground Fourier/quadrature refinement did not converge. The panel current solve refused this input with these panel controls; nothing was computed. To proceed, set current_method "volume-p1" for the P1 volume-mesh surface currents; ground_modes is already at its 4096 maximum.
```

Use `current_method: "volume-p1"` there. Explicit panel controls are used as
given; 512 ground modes are refused on this template (6e-10 to 6e-9). A very
wide cutout (for example 10 mm cutout and 5 mm strips) is refused by the panel
method for another reason, `box_size: width/height must lie in [0.25, 4]`;
use `volume-p1` there too. `tools/cutout_panel/ground_modes.py` and
`ground_modes_rule.py` reproduce these numbers.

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
