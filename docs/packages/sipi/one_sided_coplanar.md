# Grounded coplanar line with one side ground

[한국어](../../locales/ko/pages/packages/sipi/one_sided_coplanar.md)

At a board edge, or beside a ground pour on one side only, a surface trace
has a coplanar ground on one side and none on the other.
`one_sided_grounded_coplanar` builds that section: the `grounded_coplanar`
section without its left ground. All lengths are metres.

`gap` is the bottom-edge clearance to the single ground `ground_right`, a
rectangle `ground_width` wide with the signal's `thickness`; only the signal
can taper (`top_width`). The signal stays centred at x = 0 and the default
box, under either box rule, is the `grounded_coplanar` box, so the two
sections share their outer domain. For a ground on the left, mirror the
section; the line parameters are the same. The bottom plane is grounded, the
top and sides are open, and `ground_width` and the open box need their own
convergence checks.

```python
from sipi import CrossSectionDocument, one_sided_grounded_coplanar

section = one_sided_grounded_coplanar(
    width=.35e-3, gap=.2e-3, ground_width=1.5e-3, substrate_height=.2e-3,
    eps_r=4.3, thickness=35e-6, tan_delta=.02, top_width=.3e-3,
)
mesh = dict(edge_size=4e-6, far_size=.4e-3, grade=.2)
document = CrossSectionDocument(section, mesh=mesh)
assert CrossSectionDocument.loads(document.dumps()).dumps() == document.dumps()
print(section.analyze(**mesh).z0)
```

Each factory on this page builds its CrossSection without meshing or solving. The block
below builds `grounded_coplanar` with millimetre-scale values and checks the signal and
ground conductors it returns and, for a pair, the gap between the two signals' bottom
edges:

```python
from sipi import grounded_coplanar

mm = 1e-3

section = grounded_coplanar(
    width=0.2*mm, gap=0.15*mm, ground_width=0.5*mm, substrate_height=0.2*mm, eps_r=4.2,
    thickness=0.035*mm)
assert [t.name for t in section.traces if not t.ground] == ['signal']
assert [t.name for t in section.traces if t.ground] == ['ground_left', 'ground_right']
```

The template is in the template catalog: `TemplateSectionDocument` (/1 and
/2), impedance studies with `z0` and design goals.

## Validation

`tests/sipi/test_one_sided_coplanar.py` checks, on one explicit box (80 h
wide, 40 h of air; w 0.35 mm, h 0.2 mm, εr 4.3, zero thickness):

- one ground adds half the capacitance that two grounds add over the
  microstrip: ratios 0.503 and 0.501 at gaps 0.1 and 0.2 mm (gate 0.45–0.55),
  and Z0 lies between the two-sided line and the microstrip (49.61 Ω between
  46.74 and 53.00 Ω at 0.1 mm);
- a 5 mm gap gives the microstrip Z0 to 0.030 % (gate 0.1 %);
- the mirrored section (ground on the left) gives C, C0, C_loss within
  1.2e-5 (gate 1e-3; the mesh is not mirror symmetric);
- the geometry equals `grounded_coplanar` without its left ground, the boxes
  match under v1 and v2, JSON round trips, document, study and goal inputs,
  and input rejection.

These checks do not establish the effect of a board edge in the dielectric,
via fences, or a finite trace length.
