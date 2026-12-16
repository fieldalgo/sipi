# Planar-coated coplanar signals above two substrates

[한국어](../../locales/ko/pages/packages/sipi/layered_coated_coplanar.md)

These factories combine two independently specified substrate materials,
a full-width planar coating and finite rectangular side grounds:

| Signals | Bottom plane grounded | No backing plane |
|---|---|---|
| One | `layered_coated_grounded_coplanar` | `layered_coated_unbacked_coplanar` |
| Equal pair | `coupled_layered_coated_grounded_coplanar` | `coupled_layered_coated_unbacked_coplanar` |
| Unequal pair | `asymmetric_coupled_layered_coated_grounded_coplanar` | `asymmetric_coupled_layered_coated_unbacked_coplanar` |

Substrate heights exclude copper. The coating starts at their upper surface,
fills the gaps and includes all copper; `coating_height` must exceed every
signal and ground thickness. `air_height` begins above the film. This is a flat
layer, not a film of uniform normal thickness around a tapered trace.

Single-line `gap` separates bottom signal edges from the side grounds. In pairs,
`gap` separates bottom signal edges and `ground_gap` separates the outside
signals from the grounds. Grounds have explicit finite `ground_width`. Equal
signals and grounds share thickness. Unequal signals have independent bottom
widths, thicknesses and centered top widths; `ground_thickness` is separate.
Positive is left, negative right. There is no center ground or inferred 3D
connection between the side grounds.

Grounded variants have a grounded bottom computational boundary,
with open top and sides. Unbacked variants instead
have air below the finite substrate and open boundaries on all four sides;
only the two finite side grounds fix the potential. `lower_air_height` translates
both substrate layers, the film and all copper. Its default is ten times the
sum of the two substrate heights, excluding film and copper. Upper and lower
air extents require separate convergence checks.

```python
from sipi import layered_coated_unbacked_coplanar, CrossSectionDocument
section = layered_coated_unbacked_coplanar(
    width=.5e-3, gap=.2e-3, ground_width=1e-3,
    thickness=35e-6, top_width=.4e-3,
    lower_height=.3e-3, upper_height=.7e-3,
    lower_eps_r=3., upper_eps_r=5.,
    lower_tan_delta=.01, upper_tan_delta=.03,
    coating_height=80e-6, coating_eps_r=3.3, coating_tan_delta=.02,
    lower_air_height=.01, air_height=.01, box_width=.02)
text = CrossSectionDocument(section).dumps()
```

Each factory on this page builds its CrossSection without meshing or solving. The block
below builds `layered_coated_grounded_coplanar`,
`coupled_layered_coated_grounded_coplanar`,
`asymmetric_coupled_layered_coated_grounded_coplanar`,
`coupled_layered_coated_unbacked_coplanar` and
`asymmetric_coupled_layered_coated_unbacked_coplanar` with millimetre-scale values and
checks the signal and ground conductors it returns and, for a pair, the gap between the
two signals' bottom edges:

```python
from sipi import (
    layered_coated_grounded_coplanar,
    coupled_layered_coated_grounded_coplanar,
    asymmetric_coupled_layered_coated_grounded_coplanar,
    coupled_layered_coated_unbacked_coplanar,
    asymmetric_coupled_layered_coated_unbacked_coplanar,
)

mm = 1e-3

section = layered_coated_grounded_coplanar(
    width=0.2*mm, gap=0.15*mm, ground_width=0.5*mm, lower_height=0.1*mm,
    upper_height=0.12*mm, lower_eps_r=3.6, upper_eps_r=4.2, thickness=0.035*mm,
    coating_height=0.08*mm, coating_eps_r=3.3)
assert [t.name for t in section.traces if not t.ground] == ['signal']
assert [t.name for t in section.traces if t.ground] == ['ground_left', 'ground_right']

section = coupled_layered_coated_grounded_coplanar(
    width=0.2*mm, gap=0.15*mm, ground_gap=0.2*mm, ground_width=0.5*mm,
    lower_height=0.1*mm, upper_height=0.12*mm, lower_eps_r=3.6, upper_eps_r=4.2,
    thickness=0.035*mm, coating_height=0.08*mm, coating_eps_r=3.3)
assert [t.name for t in section.traces if not t.ground] == ['positive', 'negative']
assert [t.name for t in section.traces if t.ground] == ['ground_left', 'ground_right']
left, right = sorted((t for t in section.traces if not t.ground), key=lambda t: t.x)
assert abs((right.x - right.width/2) - (left.x + left.width/2) - 0.15*mm) < 1e-12

section = asymmetric_coupled_layered_coated_grounded_coplanar(
    left_width=0.2*mm, right_width=0.25*mm, gap=0.15*mm, ground_gap=0.2*mm,
    ground_width=0.5*mm, lower_height=0.1*mm, upper_height=0.12*mm, lower_eps_r=3.6,
    upper_eps_r=4.2, left_thickness=0.035*mm, right_thickness=0.035*mm,
    coating_height=0.08*mm, coating_eps_r=3.3)
assert [t.name for t in section.traces if not t.ground] == ['positive', 'negative']
assert [t.name for t in section.traces if t.ground] == ['ground_left', 'ground_right']
left, right = sorted((t for t in section.traces if not t.ground), key=lambda t: t.x)
assert abs((right.x - right.width/2) - (left.x + left.width/2) - 0.15*mm) < 1e-12

section = coupled_layered_coated_unbacked_coplanar(
    width=0.2*mm, gap=0.15*mm, ground_gap=0.2*mm, ground_width=0.5*mm,
    lower_height=0.1*mm, upper_height=0.12*mm, lower_eps_r=3.6, upper_eps_r=4.2,
    thickness=0.035*mm, coating_height=0.08*mm, coating_eps_r=3.3)
assert [t.name for t in section.traces if not t.ground] == ['positive', 'negative']
assert [t.name for t in section.traces if t.ground] == ['ground_left', 'ground_right']
left, right = sorted((t for t in section.traces if not t.ground), key=lambda t: t.x)
assert abs((right.x - right.width/2) - (left.x + left.width/2) - 0.15*mm) < 1e-12

section = asymmetric_coupled_layered_coated_unbacked_coplanar(
    left_width=0.2*mm, right_width=0.25*mm, gap=0.15*mm, ground_gap=0.2*mm,
    ground_width=0.5*mm, lower_height=0.1*mm, upper_height=0.12*mm, lower_eps_r=3.6,
    upper_eps_r=4.2, left_thickness=0.035*mm, right_thickness=0.035*mm,
    coating_height=0.08*mm, coating_eps_r=3.3)
assert [t.name for t in section.traces if not t.ground] == ['positive', 'negative']
assert [t.name for t in section.traces if t.ground] == ['ground_left', 'ground_right']
left, right = sorted((t for t in section.traces if not t.ground), key=lambda t: t.x)
assert abs((right.x - right.width/2) - (left.x + left.width/2) - 0.15*mm) < 1e-12
```

The factories support direct Python, geometry JSON, named template inputs,
reproducible parameter studies and width goals. Dedicated form integration
is separate. Single-line `z0`,
equal-pair even/odd diagnostics and unequal-pair real `z_diff_forward` at
Icommon=0 keep their existing meanings; independent symmetric modes are not
assumed for unequal signals.

Representative pairs add 0.3 mm inter-signal and 0.2 mm outside gaps. Unequal
signals use 0.4/0.7 mm widths, 25/45 µm copper, 0.32/0.55 mm top widths and
35 µm side grounds. Independent height-based complex and vacuum material
assignment in scikit-fem 12.0.2 provides a P1 energy comparison at normalized
1e-10. Edge/far/grade refinement from 5 µm/0.25 mm/0.2 to
2.5 µm/0.125 mm/0.1 uses a 1% capacitance/impedance-change gate; individually
doubling box width, above-film air and unbacked lower air uses 0.5% gates.
Uniform-substrate and air-valued-film limits use the corresponding existing
factories within 0.5%, with the same total upper height in the air-film limit.
Vacuum identities, reciprocity, positive energy, translation, ground clearances,
JSON round trips and invalid-layer rejection supplement the field checks.
These representative bounds do not qualify arbitrary layouts or measured boards.


## Saved studies and width targets

Single signals accept `z0`, equal pairs accept `z_diff` or explicit
`z_diff_forward`, and unequal pairs accept only `z_diff_forward`. Fixed pitch
preserves the relative signal centers while the outside side grounds follow
the signal edges to maintain their clearance. The two substrates, full-width
film, above-film air and optional lower air remain explicit. Fixed plane spacing
is not a surface-line parameter.

Independent PCG64 samples and saved/common execution are checked. Coating
permittivity sweeps use the same geometry; invalid normal coating heights remain
failed rows without field solves or replacement samples. Existing JSON schema
versions are reused.

Representative targets are 55 Ω for each single line and 90 Ω for each pair.
Width bounds are 0.4–0.7 mm, or unequal left width 0.32–0.8 mm. The initial mesh
uses edge 5 µm, far 0.25 mm and grade 0.2; the separate refinement halves all
three at the selected geometry. The search gate is 0.05 Ω and both requested
and refined residuals must meet 0.5 Ω. Direct/saved histories and refined values
must agree exactly. These selected-geometry checks are separate from the
nominal geometry's outer-domain convergence report.
