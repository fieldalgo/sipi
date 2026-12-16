# Planar-coated surface lines above two substrates

[한국어](../../locales/ko/pages/packages/sipi/layered_coated_microstrip.md)

Three factories place surface conductors above a backing plane and two substrate
layers inside a flat dielectric film spanning the entire computational width:

- `layered_coated_microstrip`: one signal.
- `coupled_layered_coated_microstrip`: equal signals, positive left.
- `asymmetric_coupled_layered_coated_microstrip`: independent bottom widths,
  thicknesses and centered top widths, positive left and negative right.

Both substrate heights exclude copper. Copper bottoms lie at
`lower_height + upper_height`. `coating_height` starts there, includes copper and
must exceed every conductor's thickness. `air_height` starts **above the film**;
any positive value is accepted as geometry, but small air clearance needs its own
outer-domain check. The coating is planar and fills the signal gap. It does not
represent a film of uniform thickness normal to tapered metal. Only the bottom
plane is grounded; top and side boundaries are electrically insulated.

```python
from sipi import layered_coated_microstrip, CrossSectionDocument
section = layered_coated_microstrip(
    width=.5e-3, thickness=35e-6, top_width=.4e-3,
    lower_height=.3e-3, upper_height=.7e-3,
    lower_eps_r=3., upper_eps_r=5.,
    lower_tan_delta=.01, upper_tan_delta=.03,
    coating_height=80e-6, coating_eps_r=3.3, coating_tan_delta=.02,
    air_height=.01, box_width=.02)
text = CrossSectionDocument(section).dumps()
```

Each factory on this page builds its CrossSection without meshing or solving. The block
below builds `coupled_layered_coated_microstrip` and
`asymmetric_coupled_layered_coated_microstrip` with millimetre-scale values and checks
the signal and ground conductors it returns and, for a pair, the gap between the two
signals' bottom edges:

```python
from sipi import (
    coupled_layered_coated_microstrip,
    asymmetric_coupled_layered_coated_microstrip,
)

mm = 1e-3

section = coupled_layered_coated_microstrip(
    width=0.2*mm, gap=0.15*mm, lower_height=0.1*mm, upper_height=0.12*mm,
    lower_eps_r=3.6, upper_eps_r=4.2, thickness=0.035*mm, coating_height=0.08*mm,
    coating_eps_r=3.3)
assert [t.name for t in section.traces if not t.ground] == ['positive', 'negative']
assert [t.name for t in section.traces if t.ground] == []
left, right = sorted((t for t in section.traces if not t.ground), key=lambda t: t.x)
assert abs((right.x - right.width/2) - (left.x + left.width/2) - 0.15*mm) < 1e-12

section = asymmetric_coupled_layered_coated_microstrip(
    left_width=0.2*mm, right_width=0.25*mm, gap=0.15*mm, lower_height=0.1*mm,
    upper_height=0.12*mm, lower_eps_r=3.6, upper_eps_r=4.2, left_thickness=0.035*mm,
    right_thickness=0.035*mm, coating_height=0.08*mm, coating_eps_r=3.3)
assert [t.name for t in section.traces if not t.ground] == ['positive', 'negative']
assert [t.name for t in section.traces if t.ground] == []
left, right = sorted((t for t in section.traces if not t.ground), key=lambda t: t.x)
assert abs((right.x - right.width/2) - (left.x + left.width/2) - 0.15*mm) < 1e-12
```

For a pair, `gap` separates bottom copper edges and the complete bottom span is
centered. Single-line `z0`, equal-pair even/odd summaries and unequal-pair real
`z_diff_forward` at Icommon=0 retain their existing definitions. Unequal signals
do not imply independent symmetric modes. These factories support direct Python
and geometry JSON, named template inputs, saved parameter studies and width
goals using the same factories. Dedicated workbench forms are a separate
integration.

The representative pair adds a 0.3 mm gap. The unequal case uses 0.4/0.7 mm widths,
25/45 µm thicknesses and 0.32/0.55 mm top widths. Tests independently assign
complex material by height in scikit-fem 12.0.2, comparing complex and vacuum P1
energy matrices at a 1e-10 normalized gate. Edge/far/grade refinement from
5 µm/0.25 mm/0.2 to 2.5 µm/0.125 mm/0.1 must change capacitance and the stated
impedance diagnostic by at most 1%. Doubling box width or air height separately
at the fine mesh uses a 0.5% gate. Equal-substrate and air-valued coating limits
are each compared to the corresponding existing factory within 0.5%, preserving
total outer height in the air limit. Vacuum identities, positive energy,
reciprocity, JSON round trips and invalid-layer rejection supplement these
checks. This qualifies the recorded representative sections, not every geometry
or measured PCB. Existing factories and numerical acceptance gates are preserved.


## Saved studies and width goals

Single lines use `z0`. Equal pairs accept `z_diff` or the explicit
`z_diff_forward` launch; unequal pairs accept only `z_diff_forward`.
Fixed pitch derives the edge gap from the signal widths, while substrate,
coating and above-film air heights remain explicit. Surface lines do not accept
fixed plane spacing. Material sweeps may vary coating permittivity; invalid
normal samples such as negative coating height remain failed rows and do not
trigger field solves or replacement sampling.

Representative direct/saved goals use 90 Ω for the single line and 100 Ω for
both pairs. Width bounds are 0.4–0.7 mm, or unequal left width 0.32–0.8 mm.
The starting edge/far/grade settings are 5 µm/0.25 mm/0.2; refinement halves
all three at the selected geometry. Search residual must reach 0.05 Ω and both
requested/refined residuals must meet 0.5 Ω. Direct and saved histories and
refined results are compared exactly. No new schema version is introduced.
These gates do not imply that every geometry or requested target converges.
