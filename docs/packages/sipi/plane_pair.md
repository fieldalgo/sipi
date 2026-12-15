# Power/ground plane pair impedance

[한국어](../../locales/ko/pages/packages/sipi/plane_pair.md) · [Overview](overview.md) · [Dielectric models](dielectrics.md)

`sipi.plane_pair` gives the impedance matrix Z (ports × ports × frequencies) of
two parallel copper planes with a dielectric between them: the power
distribution network's planes seen from the pads of devices, capacitors and the
regulator. `PlanePair`, `PlanePort` and their results are exported from `sipi`;
the plane pair has no saved document of its own (a [board via](via_board.md)
stores one per cavity through `sipi.via/2`). Decoupling capacitors, a
regulator and the target impedance are connected by
[`sipi.pdn`](pdn.md); this module gives the bare planes' Z and its
S-parameter/Touchstone form.

```python
import numpy as np
from sipi import circle, rectangle_outline
from sipi.dielectric import WidebandDielectric
from sipi.plane_pair import PlanePair, PlanePort

pair = PlanePair(
    rectangle_outline(0, 0, 100e-3, 80e-3),             # outline (m), as for PowerPlane
    separation=100e-6,                                  # dielectric thickness d
    dielectric=WidebandDielectric(4.2, 0.02, 1e9),      # eps_r 4.2, tan delta 0.02 at 1 GHz
    holes=[rectangle_outline(40e-3, 25e-3, 48e-3, 60e-3), circle((75e-3, 20e-3), 5e-3)],
    ports=[PlanePort("ic", rectangle_outline(19e-3, 19e-3, 21e-3, 21e-3)),
           PlanePort("cap", circle((70e-3, 55e-3), 1e-3, n=16))])

result = pair.impedance(np.geomspace(1e6, 3e9, 400))    # method="modal"
result.z                    # (400, 2, 2) ohm, port order result.port_names
result.network(50.0)        # sipi LineNetwork (power-wave S)
result.touchstone(50.0)     # Touchstone 2.0 text; no file is written
pair.modes(3e9).frequency   # resonances up to 3 GHz
```

`impedance` returns a `PlaneImpedance`: `frequency` [Hz], the symmetric `z`
[ohm] in the order of `port_names`, the `method` used and its `diagnostics`;
`network(z_ref)` and `touchstone(z_ref)` convert it. `modes` returns a
`PlaneModes`: the ascending `wavenumber` [rad/m] and resonant `frequency` [Hz].

`modes(f, method="cavity")` gives the closed-form resonances of a rectangular
outline without a mesh.

[`examples/sipi/plane_pair_impedance.py`](../../../examples/sipi/plane_pair_impedance.py)
prints this pair's capacitance, first resonances and diagnostics.

## Model

The planes are a distance d apart, far less than the wavelength, so the voltage
V(x, y) between them does not vary across the gap. With `exp(+j omega t)`,
sheet current Js (A/m) and injected current density J (A/m²):

    grad V = -Zs Js,    div Js = -Ys V + J
    Zs = j omega mu0 d + 2 (1 + j) / (sigma delta)     ohm per square
    Ys = j omega eps0 eps_r(f) / d                     S/m^2

- `delta = sqrt(2 / (omega mu0 sigma))` is the skin depth; the factor 2 counts
  both planes. `conductivity=None` gives lossless planes. See
  [conductor loss](#conductor-loss) for copper thinner than the skin depth.
- `dielectric` is a real number (lossless) or any model with
  `permittivity(frequency)` returning `eps' - j eps''`, for example
  `WidebandDielectric` (causal) or `ConstantDielectric` (not causal, see
  diagnostics).
- The edges of `holes` are open: no current crosses them. The outline is open
  by default; see [rim, shorts and conductor ports](#rim-shorts-and-conductor-ports).
  Radiation and fringing at the edges are not modelled.
- A `PlanePort` is a patch (polygon or `circle`) carrying uniform current
  density; its voltage is the patch average. A patch port may lie along an open
  polygon outline's edge; otherwise ports, holes, shorts and the outline must
  not touch.

P1 finite elements on the plane shape (galerkin stiffness K and mass M) give
`(K / Zs + Ys M) v = B i` and `Z = B^T (K / Zs + Ys M)^-1 B`. Port patches are
mesh regions, so the port vectors B are integrated exactly. The mass matrix is
half the consistent P1 mass and half its row sums. The two err on opposite
sides of the true wavenumber; the average cut the resonance error of the
rectangle below by a factor of 25 to 50 on the same meshes.

## Conductor loss

`surface_impedance` selects the surface impedance Zc of each plane in
`Zs = j omega mu0 d + 2 Zc`:

- `"skin"` (default): `Zc = (1 + j) / (sigma delta)`, the thick-copper law.
  Below the frequency where the skin depth equals `thickness` (3.57 MHz for
  35 µm copper) it understates the plane resistance, which tends to zero with
  frequency; the result then carries a warning. Results with this default are
  the same as before the option existed.
- `"finite"`: `Zc = (1 + j) / (sigma delta) coth((1 + j) t / delta)` for copper
  of thickness t carrying the current on its inner face. It tends to the sheet
  resistance `1 / (sigma t)` with internal inductance `mu0 t / 3` at low
  frequency and to the `"skin"` law at high frequency (at the crossover the two
  differ by 25 %), and raises no warning.

For a regulator at the far end of a 100 × 2 mm strip, the resistance seen at
10 Hz was 48.94 mΩ with `"finite"` (closed form 48.95 mΩ) and 1.08 mΩ with
`"skin"`. Use `"finite"` whenever the sweep goes below the crossover and the
plane resistance matters, as it does with a regulator connected
([power distribution network](pdn.md)).

## Methods

| `method` | What it does | Use |
|---|---|---|
| `"modal"` (default) | Eigenmodes `K phi = lambda M phi` once, then a sum per frequency. Modes above `mode_ratio` × the largest wavenumber of the sweep enter through three frequency-independent sums from two sparse solves (static correction to third order). | Sweeps on any shape |
| `"direct"` | One sparse factorization per frequency, uniform mode in closed form. | Checking `"modal"` |
| `"cavity"` | Closed-form modes of a rectangle with rectangular ports, no mesh. Needs a four-vertex axis-aligned outline, no holes, axis-aligned rectangular ports. | Reference; quick rectangle studies |

`mode_ratio` defaults to 3. On the plane with holes above, against `"direct"`
on the same mesh, the largest relative difference over 200 frequencies from
1 MHz to 3 GHz was 2.3e-2 at ratio 1.3 (22 modes), 1.0e-3 at 2 (49 modes) and
7.3e-5 at 3 (103 modes). With a first-order correction only, ratio 3 left 3 %
on the rectangle below.

Measured on 2026-11-29 (Linux, Python 3.12, four cores) for the example, 400
frequencies on 4488 nodes: mesh 0.29 s, modes 0.47 s, static sums 0.03 s, the
400-frequency sum 0.001 s; `"direct"` took 10.7 s.

## Mesh

`pair.mesh(edge_size=, far_size=, grade=)` returns a galerkin mesh that
`impedance(mesh=...)` and `modes(mesh=...)` reuse; mesh options can also be
passed to those calls directly.

- `edge_size`: edge length on port patches; default smallest port size / 8.
- `far_size`: largest edge length; default outline extent / 30. `impedance`
  and `modes` also keep it below the shortest wavelength /
  `cells_per_wavelength` (default 20).
- `grade`: growth of the edge length per unit distance from the ports; default
  0.15.

`impedance(..., max_frequency=f)` sizes the mode set and the default mesh for f
instead of the last sample. Calls on one mesh with one `max_frequency` reuse the
modes, so further samples inside the band cost a sum each (3.6 ms for 134
samples against 0.57 s for the first call). `max_modes=n` refuses a sweep that
needs more modes.

A port's self-impedance holds its local spreading inductance, which depends on
the mesh near the patch. On the rectangle below (lossless, low frequency) the
default mesh gave the two ports' self-inductances 0.26 % and 0.32 % low and the
mutual inductance 0.015 % low, against the closed-form mode sum. Halving
`edge_size`, `far_size` and `grade` together divided the self-inductance error
by four each time: −0.67 %, −0.17 %, −0.044 % from edge 0.5 mm, far 3.3 mm,
grade 0.2. Lowering `edge_size` alone does not converge: the growth rate
`grade` then sets the error.

## Diagnostics

`result.diagnostics` holds measured values; conditions outside the model's
range are also raised as `PlanePairWarning` and listed in
`diagnostics["warnings"]`.

- `passivity`: smallest eigenvalue of Re(Z) over the sweep divided by the
  largest |Z| entry at that frequency; `passive` when ≥ −1e-9.
- `dielectric_kk`: `dielectric_kk_mismatch(model, f_min, f_max)`. Causality
  fixes eps'(f) up to a constant from eps''(f) at all frequencies; the value is
  the spread of eps' minus that Kramers–Kronig integral over the sweep, divided
  by eps'. A constant loss tangent over D decades gives
  `(2/pi) ln(10) tan_delta D` (17.6 % for 0.02 over six decades); `WidebandDielectric`
  and a Debye model measured below 1e-13. Above 1 % a warning is raised. A
  tabulated model cannot be evaluated outside its table; the value is then
  `None` with the reason.
- `skin_depth`: the frequency below which the skin depth exceeds `thickness`
  (3.57 MHz for 35 µm copper), the number of samples below it and the `model`
  in use. With `"skin"` a warning is raised for those samples.
- `ports`: per port, its size, its size over the shortest wavelength (warning
  above 0.1) and its triangle count.
- `modes`, `mesh`: mode count, node and triangle counts, and the longest edge
  over the shortest wavelength. For `"cavity"`, `static_change_from_half` is
  the relative change of the static sum when both mode counts are halved.

`dielectric_kk_mismatch` takes any model with `permittivity(f)`. A constant loss
tangent gives the formula above; `WidebandDielectric` is causal:

```python
import numpy as np
from sipi import dielectric_kk_mismatch
from sipi.dielectric import WidebandDielectric


class ConstantLoss:
    def permittivity(self, f):
        return np.full(np.shape(f), 4.2*(1 - 0.02j))


assert dielectric_kk_mismatch(WidebandDielectric(4.2, 0.02, 1e9), 1e6, 1e10) < 1e-13
mismatch = dielectric_kk_mismatch(ConstantLoss(), 1e3, 1e9)  # six decades
assert abs(mismatch - 2/np.pi*np.log(10)*0.02*6) < 1e-6
```

## Validation (`tests/sipi/test_plane_pair.py`)

Measured on 2026-11-29, Linux, Python 3.12, pinned engine. Rectangle: 100 × 80 mm,
d = 100 µm, eps_r 4.2, tan delta 0.02 at 1 GHz (wideband), 35 µm copper, two 2 mm
square ports at (20, 20) and (70, 50) mm, 1 MHz to 3 GHz. "Largest" is the largest
relative error over the sweep.

| Case | Reference | Criterion | Measured |
|---|---|---|---|
| V0 K, M and port vectors | element formulas written out in numpy | 1e-13 | 3.1e-16, 4.7e-16, 2.8e-16 |
| V1 plane with a hole at 100 Hz, 1 kHz, 10 kHz, lossless | `Z = 1 / (j omega C)`, `C = eps0 eps_r A / d` | 3e-13 at 100 Hz, 3e-9 at 10 kHz, growing as f² | 1.15e-13, 1.15e-9 (modal and direct) |
| V2 first 12 resonances, far_size 4, 2, 1 mm | `f = c / (2 sqrt(eps_r)) sqrt((m/a)² + (n/b)²)` | 5e-4, 1e-4, 2e-5; default mesh 2e-4 | 1.9e-4, 3.6e-5, 6.6e-6; 6.2e-5 |
| V3 closed-form mode sum | plain double sum written out in the test | 1e-12 | 8.2e-15 |
| V3 mode sum, `cavity_lobes` 4→8→16→32 | its own doubling | 3e-4, 4e-5, 5e-6 | 9.1e-5, 1.2e-5, 1.5e-6 |
| V3 FEM on three meshes (each half the last) | mode sum, `cavity_lobes` 32 | each ≥ 2.5 × lower; finest Z21 4e-3, Z11/Z22 2e-2 | Z11 0.100, 0.026, 0.0065; Z21 0.027, 0.0074, 0.0015; Z22 0.122, 0.032, 0.0080 |
| V3 FEM, default mesh | mode sum | largest Z11/Z22 0.1, Z21 0.02; median 3e-4 | largest 0.035, 0.044, 0.0065; median 9.4e-5 (Z11, Z22), 6.5e-7 (Z21) |
| V4 strip 100 × 2 mm, full-width 2 mm end ports, sizes 1, 0.5, 0.25 mm | open-ended line with patch-averaged ends, closed form | each ≥ 2.5 × lower; finest Z11/Z22 2.5e-3, Z21 1.5e-4 | Z11 1.4e-2, 3.2e-3, 8.4e-4; Z21 1.4e-3, 2.7e-4, 4.6e-5 |
| V5 plane with two holes, ratios 1.3, 2, 3 | `"direct"` on the same mesh | 6e-2, 3e-3, 2e-4 | 2.3e-2, 1.0e-3, 7.3e-5 |
| V5 mesh small enough to take every mode | `"direct"` | 1e-10 | 4.6e-14 |
| Disc r = 30 mm, centred port | `J0'(k r) = 0`: k r = 3.8317, 7.0156 | 2e-4 | 4.6e-5, 2.2e-5 |
| Kramers–Kronig value, constant tan delta 0.02, 1, 3, 6 decades | `(2/pi) ln(10) tan_delta D` | 1e-9 relative | 1e-13 |
| S from Z | `(Z − Zr)(Z + Zr)^-1`, `LineNetwork.renormalized`, scikit-rf `z2s` | 1e-10 | passed |

The largest FEM errors sit at the sharp minima and maxima of |Z|. There a shift
of a resonance by a fraction of its width shows in full, which is why the
largest error (3.5 % on Z11 with the default mesh, at the 285 MHz minimum) is
far above the median (0.009 %).

### Side by side with the independent prototype

The method was first studied in an independent prototype (structured grids,
first-order static correction, consistent mass). Its problems were run again
here with its error measure, max |ΔZ| / max |Z| over the sweep, which is far
smaller than the point-by-point measure above because the peaks set the scale.
Common data: 50 × 40 mm, d = 0.1 mm, eps_r 4.3, constant tan delta 0.02, copper
5.8e7 S/m, 1 mm square ports at (10, 10), (40, 30), (25, 20) mm. These runs are
measurements, not part of the test suite (2026-11-29).

| Problem | Prototype | Here |
|---|---|---|
| Mode sum against itself with 400 modes per direction, Z11, 120 frequencies 1 MHz to 3 GHz | 100: 1.3e-5; 200: 1.5e-6 | 100: 1.4e-5; 200: 1.9e-6 |
| FEM against the mode sum, same sweep | h = 0.5, 0.25, 0.125 mm: Z21 1.5e-4, 3.8e-5, 9.5e-6; Z11 2.9e-4, 1.0e-4, 5.1e-5 | 4615, 18230, 72362 nodes (far_size 1, 0.5, 0.25 mm): Z21 4.9e-6, 1.0e-6, 2.4e-7; Z11 5.4e-5, 1.4e-5, 4.0e-6. Default mesh (4942 nodes): Z21 6.9e-5, Z11 8.5e-5 |
| Strip 100 × 2 mm, end patches 0.4 and 0.1 mm, 200 frequencies 10 MHz to 3 GHz, lossless and lossy: mode sum (2000 modes along the strip) against the closed-form line | ≤ 2.4e-7 | Z11 1.1e-8 to 2.3e-7; Z21 ≤ 6e-15 |
| The same strip: patch ports against point ports `Z0 / tanh(gamma L)` | 1.1e-3 (0.4 mm), 2.7e-4 (0.1 mm) | lossless 1.1e-3, 2.7e-4; lossy 1.5e-3, 3.8e-4 |
| The same strip: FEM (far_size 0.25 mm) against the closed-form line | not run | Z11 8.4e-6 to 3.1e-5; Z21 3.7e-6 to 8.5e-6 |
| Plane with a 30 × 25 mm corner cut, ports 1 and 2, 60 frequencies: modes with static correction against direct | 5, 20, 80 modes: 4.2e-4, 1.9e-4, 2.4e-5 | 5, 20, 78 modes (ratio 1.4, 3, 6.3; 22536 nodes): 3.9e-5, 3.3e-7, 3.1e-9 |

## Rim, shorts and conductor ports

```python
import numpy as np
from sipi import PlanePair, PlanePort, circle

mm = 1e-3
pair = PlanePair(
    circle((0, 0), 8*mm, n=128), separation=0.4*mm, dielectric=4.0, conductivity=None,
    rim="shorted",                                                  # "open" (default), "shorted", "matched"
    shorts=[circle((0.6*mm*np.cos(a), 0.6*mm*np.sin(a)), 0.125*mm)  # ground vias: V = 0
            for a in np.pi/4 + np.pi/2*np.arange(4)],
    ports=[PlanePort("barrel", circle((0, 0), 0.125*mm), contact="conductor")])
pair.impedance([1e7, 5e9]).z[:, 0, 0]          # barrel impedance between the planes (ohm)
pair.modes(10e9).frequency                      # resonances with the barrel open (Hz)
```

- `rim="open"` (default) is the bare edge above. `rim="shorted"` holds the
  outline at V = 0: a via fence or a metal wall joining the planes. Then there
  is no uniform mode, and the impedance is inductive at low frequency.
  `rim="matched"` needs a circular outline and lets an outgoing cylindrical
  wave leave: `dV/dn = −k H1(kR) / H0(kR) V` with `k = sqrt(−Zs Ys)` and the
  Hankel functions of the second kind. That is exact for the part of the field
  that is axisymmetric about the circle's centre, so it stands for an infinite
  plane pair around sources near the centre. The condition depends on
  frequency, so a matched rim needs `method="direct"` and has no modes.
- `shorts` are conductors joining the two planes, such as ground vias: holes
  whose edge is held at V = 0.
- `PlanePort(name, shape, contact="conductor")` is a hole whose whole edge is
  one potential, the port voltage, with the port current entering along it: a
  via barrel passing through both planes. A uniform-current patch of the same
  size reads a higher low-frequency inductance: the patch average adds about
  `μ0 d / (8π)`.
- `method="cavity"` (closed-form rectangle) accepts a shorted rim, with patch
  ports only and no shorts.

## Limits

- One plane pair with one homogeneous dielectric; no vias, no other layers, no
  coupling to another pair through holes.
- Edges without fringing or radiation (a matched rim takes only the
  axisymmetric outgoing wave exactly); planes of equal conductivity; no
  surface roughness.
- The default `sqrt(f)` conductor loss holds where the skin depth is below the
  copper thickness (reported); `surface_impedance="finite"` removes this limit.
- Frequencies must be above zero: without shorts or a shorted rim the bare pair
  is an open circuit at DC.
- Decoupling capacitors, a regulator, the target impedance and the saved
  document are in [`sipi.pdn`](pdn.md).
