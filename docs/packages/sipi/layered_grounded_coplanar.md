# Grounded coplanar copper above two substrate layers

[한국어](../../locales/ko/pages/packages/sipi/layered_grounded_coplanar.md)

Three factories retain finite side grounds and a bottom reference plane while
specifying two separate substrate layers beneath all copper:

- `layered_grounded_coplanar`: one signal; `gap` is its bottom-edge ground gap.
- `coupled_layered_grounded_coplanar`: equal signals; `gap` separates them and
  `ground_gap` separates each outer signal edge from its adjacent ground.
- `asymmetric_coupled_layered_grounded_coplanar`: independent left/right signal
  widths, thicknesses and optional centred top widths. Ground thickness is explicit.

Both `lower_height` and `upper_height` exclude copper. Every conductor bottom is
at their sum. Each layer has separate permittivity and loss tangent. The lower
plane and both finite side grounds share reference potential; the upper and side
box boundaries are open. Air height includes copper. Grounds are rectangular.
The single and equal-pair factories share copper thickness with their grounds;
the unequal factory never infers ground thickness from a signal. Signal taper
widths do not change the stated bottom-edge gap definitions. There is no central
ground between signals. The complete signal bottom span stays centred.

```python
from sipi import layered_grounded_coplanar, CrossSectionDocument
section = layered_grounded_coplanar(
    width=.5e-3, gap=.2e-3, ground_width=1e-3,
    thickness=35e-6, top_width=.4e-3,
    lower_height=.3e-3, upper_height=.7e-3,
    lower_eps_r=3., upper_eps_r=5.,
    lower_tan_delta=.01, upper_tan_delta=.03,
    box_width=.02, air_height=.01,
)
document = CrossSectionDocument(section,
    mesh=dict(edge_size=5e-6, far_size=.25e-3, grade=.2))
line = document.analyze()
```

Each factory on this page builds its CrossSection without meshing or solving. The block
below builds `coupled_layered_grounded_coplanar` and
`asymmetric_coupled_layered_grounded_coplanar` with millimetre-scale values and checks
the signal and ground conductors it returns and, for a pair, the gap between the two
signals' bottom edges:

```python
from sipi import (
    coupled_layered_grounded_coplanar,
    asymmetric_coupled_layered_grounded_coplanar,
)

mm = 1e-3

section = coupled_layered_grounded_coplanar(
    width=0.2*mm, gap=0.15*mm, ground_gap=0.2*mm, ground_width=0.5*mm,
    lower_height=0.1*mm, upper_height=0.12*mm, lower_eps_r=3.6, upper_eps_r=4.2,
    thickness=0.035*mm)
assert [t.name for t in section.traces if not t.ground] == ['positive', 'negative']
assert [t.name for t in section.traces if t.ground] == ['ground_left', 'ground_right']
left, right = sorted((t for t in section.traces if not t.ground), key=lambda t: t.x)
assert abs((right.x - right.width/2) - (left.x + left.width/2) - 0.15*mm) < 1e-12

section = asymmetric_coupled_layered_grounded_coplanar(
    left_width=0.2*mm, right_width=0.25*mm, gap=0.15*mm, ground_gap=0.2*mm,
    ground_width=0.5*mm, lower_height=0.1*mm, upper_height=0.12*mm, lower_eps_r=3.6,
    upper_eps_r=4.2, left_thickness=0.035*mm, right_thickness=0.035*mm)
assert [t.name for t in section.traces if not t.ground] == ['positive', 'negative']
assert [t.name for t in section.traces if t.ground] == ['ground_left', 'ground_right']
left, right = sorted((t for t in section.traces if not t.ground), key=lambda t: t.x)
assert abs((right.x - right.width/2) - (left.x + left.width/2) - 0.15*mm) < 1e-12
```

These are geometry factories; save their output with `CrossSectionDocument`.
The named factories also support TemplateSectionDocument, impedance studies and
width-goal documents. The local workbench provides dedicated forms for all three
geometries, saved controls and native/Worker network calculations. Scalar `z0` applies to the single line, even/odd summaries to the equal
pair. The unequal pair uses the real lossless `z_diff_forward` launch at Icommon=0;
it does not assume independent symmetric modes. Copper loss, roughness,
frequency-dependent materials and 3D ground connectivity are not inferred.

The representative tests use the dimensions above. The equal pair adds a 0.3 mm
signal gap and a 0.2 mm ground gap. The unequal pair uses 0.4/0.7 mm widths,
25/45 µm thicknesses, 0.32/0.55 mm top widths and 35 µm grounds. Independent
scikit-fem 12.0.2 P1 energy uses separately assigned height-based complex material
and vacuum coefficients on the same geometric mesh. The preregistered normalized
matrix gate is 1e-10. Separate mesh change in C and the appropriate impedance is
bounded by 1%; doubling box width or air height individually is bounded by 0.5%.
The equal-material comparison with a single substrate is bounded by 0.5%.
These checks qualify those geometries, not all ground widths or measured boards.

Run `PYTHONPATH=src OPENPHYSICS_REQUIRE_CROSSCHECK=1 python -m pytest -q tests/sipi/test_layered_grounded_coplanar.py`
in the qualified reference environment. Preserve failed trials and use separate
mesh/outer checks when choosing a different physical range.

## Saved studies and width targets

Stored studies preserve independent substrate and ground dimensions. The single
line accepts `z0`; equal pairs accept `z_diff` or the explicit `z_diff_forward`
diagnostic; unequal pairs accept only `z_diff_forward`. Fixed pitch holds relative
signal-centre spacing and derives the signal gap from widths. Finite side grounds
move with the outside signal edges to retain the specified `ground_gap`; their
absolute positions are not fixed. Surface stacks reject `fixed_plane_spacing_m`.
Invalid normal ground-width samples keep failed rows without field solves.

The representative stored targets use 60 Ω for the single line and 100 Ω for
each pair. Width bounds are 0.4–0.7 mm for the single/equal forms, or left width
0.32–0.8 mm for the unequal form. Other dimensions, including top widths and
ground thicknesses, remain explicit. These targets use edge size 2.5 µm, far
size 0.125 mm and grade 0.1, a 0.1 Ω search residual and a 0.5 Ω final tolerance.
The separate half-size/half-grade mesh must also meet the final tolerance.
Saved and direct executions retain the same evaluation history; input loading
and normalization do not solve fields. Existing JSON schema versions are reused.
