# DC and AC conductor current diffusion

[한국어](../../locales/ko/pages/packages/sipi/conductor_diffusion.md)

[Cross-sections](overview.md) · [Uniform-line networks](network.md)

`sipi.conductor_diffusion.conductor_impedance` solves longitudinal currents
inside finite metal volumes and the surrounding magnetic field. It extracts
series impedance Z, resistance R and **total** inductance L, including the metal
interior. It supports DC and resolved skin/proximity current redistribution;
it does not extrapolate a high-frequency surface resistance to DC.

## Construct a volume mesh

```python
from sipi import microstrip
from sipi.conductor_mesh import mesh_conductor_section

section = microstrip(width=.4e-3, substrate_height=.5e-3, thickness=.1e-3,
                     eps_r=4, air_height=.5e-3, box_width=2e-3)
volume = mesh_conductor_section(section, ground_thickness=.1e-3, padding=2e-3,
                               metal_size=25e-6, far_size=.25e-3, grade=.1)
series = volume.impedance([0, 1e3, 1e5], conductivity=58e6, keep_fields=True)
print(series.R[:, 0, 0])  # ohm/m
print(series.L[:, 0, 0])  # H/m, including internal inductance
```

The runnable [example](../../../examples/sipi/conductor_diffusion.py) reports
resolution and conservation diagnostics as well. All lengths are metres;
frequencies are Hz, conductivity is S/m. `relative_permeability=1` is uniform
**everywhere**, including nonconducting regions.

`mesh_conductor_section` accepts a `CrossSection` with positive-thickness
rectangular or centred tapered traces. It preserves signal names/order.
All ground traces and box grounds belong to one common return group:

- Bottom/top grounds become finite plates of width `section.width`, extending
  outward from the dielectric box by `ground_thickness`.
- Side grounds become outward strips of that thickness, joining horizontal
  plates without overlapping their areas. A side strip ends exactly on the
  outer plate face even where `low + (high - low)` rounds an ulp off it; such
  closed sections (for example a 0.78 mm dielectric with 0.1 mm plates) used to
  be refused with "zero-length edge".
- The magnetic box extends `padding` beyond this construction on each side;
  its exterior nodes fix Az=0. Nonconducting regions and metal interiors both
  have conforming P1 triangles. Dielectric permittivity is not used here.
- `metal_size`, `far_size` and `grade` control target mesh sizes. They are not
  measured edge lengths or accuracy estimates. `0 < min_angle < 34`,
  `far_size >= metal_size > 0`, `grade >= 0`, positive thickness/padding apply.
- With `dielectric_interfaces=True`, a rectangular or tapered trace face within
  the merge distance (1e-9 of the magnetic box diagonal, padding included) of
  an inner layer boundary, but not on it (for example `h + 1e-18`), is placed on
  the boundary, as `CrossSection.mesh` does; such inputs were refused. Polygon
  traces and metal cores keep their geometry. Other coordinates that close are
  refused with a message naming them and the fix. Above meshine's 300,000-point
  limit, the message gives the settings, the metal area in units of
  `metal_size**2` and what to raise first (`metal_size`, while
  `max_edge_over_skin_depth` stays at most 1). Inputs that mesh are unchanged
  bit for bit. When the box-ground plates are more than half of the metal area,
  the message also gives their share and says that a thinner `ground_thickness`,
  a narrower section or ground traces in place of a full-width plate shrink
  them first; check R and L against a thicker plate before relying on a thinner
  one. The 300,000-point limit itself is meshine's and is not changed.

### metal_size from the skin depth

The impedance solve refuses a mesh whose longest metal edge exceeds the skin
depth at any requested frequency. The actual edges of these meshes are longer
than the target: on thin-film coplanar lines (665 nm gold) they reached 1.18–1.23
times `metal_size`, so a target of 0.8 skin depths was refused. Give the highest
frequency instead of a size:

```python
from sipi import templates
from sipi.conductor_mesh import mesh_conductor_section, skin_depth_metal_size

um = 1e-6
section = templates.unbacked_coplanar(width=10*um, gap=1*um, ground_width=10*um, substrate_height=100*um,
                                      eps_r=1., thickness=.3*um, box_width=400*um)
volume = mesh_conductor_section(section, ground_thickness=um, padding=200*um, far_size=50*um,
                                metal_size=None, max_frequency=100e9, conductivity=4e7)
print(volume.settings['metal_size'], skin_depth_metal_size(100e9, 4e7))   # the same, m
series = volume.impedance([1e9, 100e9], conductivity=4e7)
print(series.max_edge_over_skin_depth)   # at most 1
```

With `metal_size=None`, `max_frequency` (Hz), `conductivity` (S/m) and the
optional `relative_permeability` choose `metal_size` = 0.6 skin depths at
`max_frequency` (`SKIN_DEPTH_FRACTION`); with arrays the largest conductivity and
permeability, the thinnest depth, are used. The mesh is the same as with that
explicit `metal_size`, and `settings['metal_size_rule']` records the frequency and
fraction. These three inputs only choose the size: they are refused next to an
explicit `metal_size`, and `impedance` still takes its own conductivity. The rule
satisfies the resolution gate; it is not a convergence result, so refine and
compare as before. When the gate refuses a mesh, its message gives the
frequency, the edge-to-depth ratio and this remedy.

The existing dielectric-only `CrossSection.mesh()` has holes for conductors
and cannot be passed as a metal-volume mesh. Its box boundary and the finite
plates above are different physical boundary contracts. Existing JSON v1/v2
save the cross-section only: **no volume-mesh JSON contract or automatic
matched-geometry dielectric/conductor extraction is provided by this API**.

## Direct mesh contract and formulation

`conductor_impedance(mesh, frequency, signals=..., ground=...,
conductivity=..., magnetic_boundary=...)` accepts a galerkin triangular mesh.
`signals` maps signal names to **triangle indices** in metal volumes; `ground`
is another triangle set. Different groups cannot overlap or touch at nodes.
Disconnected pieces of the reference share one longitudinal electric-field
constant. `magnetic_boundary` contains exterior **node indices** fixing Az=0;
other exterior edges have the zero natural magnetic flux condition. Choose the
boundary deliberately and test domain enlargement.

With exp(+jωt), positive elementwise conductivity σ in metal (zero outside),
positive elementwise permeability µ, and P1 basis φ, the assembled problem is

```text
Kij = integral grad(phi_i).grad(phi_j)/mu
Mij = integral sigma*phi_i*phi_j
Qig = integral sigma*chi_g*phi_i
Dgg = integral sigma*chi_g
(K + j*omega*M) A - Q E = 0
D E - j*omega*Q.T A = I
```

For N signals, the current matrix S has identity signal rows and a final row
of −1 for the common return. Each column excites +1 A in one signal and −1 A
in the reference; other signals carry zero net current. The solver uses a
small current-constraint Schur system after the magnetic solve; Z=S.T E.
R=Re Z and L=Im Z/ω. At DC, E=D⁻¹S, K A=Q E, and L=A.T K A. This is a DC
energy limit, not division by zero. The DC resistance is `diag(1/D_signal) + 1/D_ground`, with each D equal to
the sum of conductivity times triangle area. For uniform metal this reduces
to the exact polygonal area result `diag(1/(sigma*signal_area)) + 1/(sigma*ground_area)`.

Frequencies must be nonnegative and strictly increasing. At every positive
frequency every metal element must satisfy σ/(ωε₀) >= 1000 and **each actual
metal triangle edge <= its local skin depth**, δ=sqrt(2/(ωµσ)). This is a necessary resolution gate,
not a convergence certificate. High frequencies can require many triangles.
There is no automatic surface/volume switch or unverified interpolation.

## Results and propagation

For F frequencies, N signals and G=N+1 conductor groups:

| Field | Shape and units |
|---|---|
| `Z`, `R`, `L` | (F,N,N); ohm/m, ohm/m, H/m |
| `voltage_gradient` | (F,G,N), V/m for unit-current excitations |
| `current_integrals` | (F,G,N), A; checked against S |
| `skin_depth`, `max_edge_over_skin_depth` | (F,), minimum metal skin depth in m and maximum local edge/skin-depth ratio; DC gives infinity and zero |
| `current_error`, `power_error`, `magnetic_energy_error` | (F,), maximum current residual in A and relative energy residuals |
| `vector_potential` | Optional (F,nodes,N), Wb/m |
| `current_density` | Optional (F,triangles,N), A/m²; **element-centre** Jz, zero outside metal, not peak current |

`keep_fields=True` retains the two field arrays; otherwise both are None.
Results copy/freeze their arrays. Direct construction of the result dataclass
is not an independent validation certificate. The solve checks current error
<=1e-10 A, Joule/impedance and magnetic-energy/L relative residuals <=1e-9,
and impedance reciprocity <=1e-10. Local consistent P1 mass integration avoids
subtracting large global electric-field terms in the Joule check.

`series.network(C=..., G=..., length=..., z_ref=50)` propagates using this R
and **total L exactly once**. The caller must supply C/G for the same conductor
geometry/reference order and appropriate electric boundary. Do not add a
separate external L or silently mix finite plates with infinite box grounds.
The generic propagation test supplies explicit C/G; it is not an independent
dielectric extraction for these volumes.

## Validation and limits

The required tests are `tests/sipi/test_conductor_diffusion.py` and
`tests/sipi/test_conductor_mesh.py`. Measured on Python 3.12, NumPy 2.5.4,
SciPy 1.18.1, scikit-fem 12.0.2; the latter is test-only, with no new runtime
dependency.

| Case | Acceptance | Measured |
|---|---|---|
| Solid coax centre a=.5 mm, finite return b=1.5/c=2 mm, σ=58 MS/m; 100 Hz–1 MHz | Independent cylindrical Bessel solution; decreasing error, finest R/L/Z within 1% | 1 MHz R error 1.7341% → .44448% → .11380% for radial counts 16/32/64 and 256 angular cells; finest L error .01542% |
| Same coax at DC | Circle-to-polygon R error <.1%; L vs 100 Hz within 1% | R error .01004%; L passes |
| Two rectangular signals and return, DC | Exact polygon-area resistance matrix, relative 1e-10 | Pass; AC current redistribution, reciprocal/passive network also checked |
| Independent scikit-fem P1 forms, direct augmented solve, 10 kHz coax | Same-mesh Z relative difference <1e-9 | 9.40e-15; does not establish mesh convergence |
| Microstrip in example, metal size 50→25 µm and exterior refinement, 100 kHz | R/L mesh change <1% | R .51886357→.51887859 ohm/m; L 485.2423→489.1627 nH/m |
| Same fine microstrip, padding 2→4 mm | L change <2% | 489.1627→495.2537 nH/m; boundary error remains separate |
| Rectangle/taper, upper/lower/side/coplanar grounds | Metal areas and DC R relative 1e-10 | Pass |

The Bessel reference uses k=sqrt(jωµσ), solid-centre I0/I1 and finite-tube
I/K modified Bessel solutions with H(b)=I/(2πb), H(c)=0, plus external
jωµ ln(b/a)/(2π). It resolves skin depth across the metal; the independent
assembly comparison tests the algebra on a common mesh. These are separate
forms of evidence, not an accuracy promise for every PCB geometry.

This is a 2D longitudinal magnetoquasistatic model. Displacement current in
metal, radiation, automatic roughness or temperature models,
nonlinear, lossy or dispersive magnetic media, and 3D transitions are
not implemented. Refine both metal and exterior meshes and enlarge the
magnetic boundary for each new geometry/frequency range.

For matched finite-box dielectric extraction and volume JSON, use the separate
[volume line model](volume_line.md).

## Piecewise conductivity in the metal

`conductivity` also accepts a real array of shape `(mesh.num_triangles,)`, in
exactly that mesh's triangle order: strictly positive in every signal/return
triangle, exactly zero everywhere else. Values are constant within an element.
Booleans, complex/object arrays, nonfinite values and implicit broadcasting are
rejected. The input is copied; it is never modified. A material boundary must
follow triangle edges; assigning values at centroids does not resolve a layer
that is thinner than the mesh. A newly generated mesh needs a newly assigned
conductivity field. Permeability may also be elementwise; see the linked magnetic-material contract.

For example, assign different conductivities to the inner and return metal of
a coaxial volume mesh, then extract the same conserved currents:

```python
import numpy as np
from galerkin import disk_mesh
from sipi.conductor_diffusion import conductor_impedance

mesh = disk_mesh([.5e-3, 1.5e-3, 2e-3, 3e-3], [8, 8, 8, 4], 64)
inner = np.flatnonzero(mesh.regions == 0)
return_metal = np.flatnonzero(mesh.regions == 2)
sigma = np.zeros(mesh.num_triangles)
sigma[inner] = 58e6
sigma[return_metal] = 20e6
result = conductor_impedance(
    mesh, [0, 1e4], signals={'inner': inner}, ground=return_metal,
    conductivity=sigma, magnetic_boundary=mesh.boundary['outer'], keep_fields=True,
)
assert max(result.current_error) < 1e-10
```

The reported `skin_depth` is the smallest metal skin depth at each frequency.
The resolution ratio uses each element's own conductivity and longest edge;
it does not divide the globally largest edge by the globally smallest depth.
The good-conductor condition must hold in the least conductive metal too.
No new relaxation of the current, power, magnetic-energy or reciprocity gates
is introduced. At DC, each connected group shares one E and its local J=σE;
spatially varying current is physical even before skin/proximity effects.

`MeshedConductors.impedance` and direct `volume_line` forward the same array
on the full volume mesh. Dielectric C/G extraction is unchanged; total L is
still used once. `sipi.volume-line/1` saved documents retain scalar conductivity:
mesh-indexed arrays are not portable saved geometry and are rejected there.
The separate [volume-line v2 named material contract](volume_line.md#named-metal-inputs-v2)
saves one conductivity per signal and one for the common return; it does not
serialize arbitrary per-triangle fields.

The dedicated `test_spatial_conductivity.py` checks analytical piecewise DC
resistance/current, the independent scikit-fem augmented system (Z, Jz and Az,
normalized error <1e-9), and mixed-metal coax Bessel convergence. With inner
58 MS/m and return 20 MS/m, 100 Hz–1 MHz, radial counts 16/32/64 and 256 angular
cells, maximum R/L/Z errors are 1.3471%, .34470%, .088602%; the final gate is
1%. Enlarging the exterior from 3 to 6 mm changes Z by less than 1e-9 relative.
These checks establish the explicit piecewise model, not measured plating,
automatically generated foil roughness or temperature-dependent material fits.

[Explicit core/coating interfaces](metal_cores.md) provide conforming internal metal regions for spatial conductivity.

See [piecewise permeability](spatial_permeability.md) for explicit linear magnetic material fields.
