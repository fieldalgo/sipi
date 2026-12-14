# Single via as an axisymmetric full-wave problem (`sipi.via_tm0`)

[한국어](../../locales/ko/pages/packages/sipi/via_tm0.md) · [Single via (`sipi.via/1`)](via.md) · [Single via on a board (`sipi.via/2`)](via_board.md)

`sipi.via_tm0` solves a [single via](via.md) as a full-wave problem in the (r, z) meridian plane, the
TM0 field of a body of revolution, instead of the quasi-static coaxial sections of `Via.analyze`. It
turns the `Via` into an OpenPhysics `em.tm0_axisymmetric` document and runs it with `simcase.run`; the
OpenPhysics `simcase` package with that document kind must be installed. Use it to check the via model
on a given stackup; it is slower (seconds to tens of minutes) and represents fewer vias.

The module is available as `sipi.via_tm0` and is not exported from `sipi`.

```python
import numpy as np
from sipi import GroundViaRing, Via, ViaDielectric, ViaMetal
from sipi.via_tm0 import analyze_via_tm0, via_tm0_document

mm = 1e-3
via = Via([ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'plane'), ViaMetal('L4', 'signal')],
          [ViaDielectric(0.15*mm, 4.0, 0.01), ViaDielectric(0.4*mm, 4.0, 0.01), ViaDielectric(0.15*mm, 4.0, 0.01)],
          0.25*mm, {'L1': 0.5*mm, 'L4': 0.5*mm}, {'L2': 0.7*mm, 'L3': 0.7*mm},
          GroundViaRing(4, 0.6*mm, 0.25*mm), 'L1', 'L4')
f = np.array([1e8, 1e9, 2e9])
doc = via_tm0_document(via, f, metal_thickness=35e-6)       # the em.tm0_axisymmetric document (a dict)
result = analyze_via_tm0(via, f, metal_thickness=35e-6)     # needs simcase
result.network                    # 2-port LineNetwork ('entry', 'exit'), 50 ohm, exp(+j omega t)
result.engine_scattering          # simcase's S, exp(-i omega t), ports ('top', 'bottom') at the lead-in ends
result.record()['f_max_hz']
```

## Model

- **Return path.** The ground-via ring is the conducting wall r = r_eq of `Via.equivalent_radius()`,
  the equivalent radius the via model uses (`ring_refinement` is passed to it). The comparison with the
  via model therefore checks the TEM-section approximation, not the ring approximation.
- **Stackup.** Every dielectric layer is a rectangle with eps_r (1 − j tan_delta). The barrel, the pads
  and the planes outside their antipads are perfect conductors. Every metal is a slab of
  `metal_thickness` (m, required) centred on its zero-thickness height: inner metals take half of it
  from each neighbouring dielectric, outer metals stand out by half. The thickness must be smaller than
  every dielectric layer.
- **Ports.** Each port is the barrel continued as an air coaxial lead-in (inner radius drill/2, outer
  r_eq) of length 3 r_eq beyond the outer copper face of its layer; the solver's coaxial TEM ports sit
  at the lead-in ends. The network is referred to the outer copper faces with the analytic air line,
  conjugated to exp(+j omega t) and renormalised from the lead-in Z0 = eta0 ln(r_eq/a)/(2 pi) to `z_ref`
  (formulas in the module docstring).
- **Mesh.** `refinement` 0–3 halves the sizes per step: element size r_eq/8, and distance gradings from
  every interface between adjacent layers starting at `metal_thickness` (each runs into its metal's pad
  and antipad edges).

### Port reference

The `sipi.via/1` port is the barrel at its pad layer with an open barrel end beyond it, and its
`ViaResult.end_capacitance` is the field beyond that end. Here the barrel continues as a matched
coaxial line, so that open end does not exist; the fringing field of the outer pad face into the
lead-in remains in the result. To compare S with the via model, remove `end_capacitance` from the
via model as a shunt admittance at each port (as the validation below does).

## Upper frequency and refused inputs

`analyze_via_tm0` and `via_tm0_document` take 0 < f ≤ the `return_loop` limit of
`Via.frequency_limit()`: the wall stands for the ring only there. The `section_length` rule is a rule of
the quasi-static model and is recorded in `f_max_basis` but not enforced. Refused by name, before
meshing:

| Input | Why |
|---|---|
| `entry` or `exit` on an inner layer | a trace leaving the barrel there has no axisymmetric coaxial-port equivalent; vias with a stub below an inner exit are not representable |
| a backdrilled via | its exit is necessarily on an inner layer |
| a `BoardVia` with a board | the board outline's cavity resonances are outside an equivalent-wall model; use [`sipi.via/2`](via_board.md) |
| a `BoardVia` with a `plane_conductor` | metals are perfect conductors here |
| f = 0, f above `return_loop`, `metal_thickness` not below every dielectric, `refinement` outside 0–3 | the coaxial ports need a wave; see above |

Fewer than four ground vias around a barrel that enters a plane-pair cavity are already refused when
the `Via` is built.

## Result and record

`ViaTM0Result` holds `network`, `engine_scattering` (F, 2, 2) and `engine_ports`, the `document` it
solved, `equivalent_radius`, `coax_impedance` [ohm], `lead_in_length` [m], `metal_thickness` [m],
`refinement`, `mesh_nodes`, `f_max` [Hz] with `f_max_basis`, and `warnings` (those of the via model).
`record()` gives a JSON summary `sipi.via-tm0-result/1` without S-parameters.

## Validation (`tests/sipi/test_via_tm0.py`)

Criteria were registered before any result. Default tests:

- **Identity.** The engine S equals `simcase.run` of the built document bit for bit; the network equals
  the stated reference-plane shift, conjugation and renormalisation within 1e-13.
- **Consistency.** max |S − Sᵀ| ≤ 1e-10 and the eigenvalues of I − SᴴS ≥ −1e-10; swapping entry and
  exit reverses the ports bit for bit; refusals.

Against the via model (`Via.analyze`, refinement 0, `end_capacitance` removed at both ports), three
stackups: the four-layer stackup of the [via model's independent capacitance
check](via.md#validation) (ring of 8 at 1.17 mm), the eight-layer stackup of that check with ports on
L1 and L8 (ring of 8 at 1.51 mm), and the four-layer example of the [board-via page](via_board.md) without
a board (ring of 4 at 0.6 mm, tanδ 0.01). TM0 at refinement 2, copper 35 µm, 21 frequencies up to f_max.
The S comparison below f_max/4 is a test defined only when `SIPI_VIA_TM0_V2=1` (18–98 min per case);
the other rows were measured once and are not asserted:

| Check | Criterion | Measured | |
|---|---|---|---|
| S below f_max/4 | \|ΔS21\|, \|ΔS11\| ≤ 0.02 | 0.0074, 0.0092; 0.0059, 0.0107; 0.0103, 0.0121 | met |
| Total shunt capacitance Im(ΣY)/ω at 10 MHz | within 1 % of the via model's C minus its end capacitance | +14.7 %, +19.9 %, +20.1 % | **not met** |
| Mesh convergence, refinements 0, 1, 2 | finest change ≤ 1/3 of the previous at every f ≤ f_max/4 | ratio 0.348, 0.354, 0.367 | **not met** |
| Reciprocity and passivity at every refinement | 1e-10 | ≤ 4.3e-13 | met |

Not met, recorded with the criteria unchanged:
- **Capacitance.** The TM0 capacitance lies between the via model with its end capacitance removed and
  with it kept (+4.8 %, +9.9 %, +4.2 % against the kept value). It falls with refinement (for example
  +17.3, +15.4, +14.7 %) and with thinner copper (+7.9 % and +9.5 % at 10 µm, refinement 1).
  Hypothesis, not tested: the TM0 port keeps the outer pad face's fringing field, which the comparison
  subtracts, and the copper thickness adds edge area that the zero-thickness via model does not have.
- **Convergence.** The ratio is the same at every frequency, an observed order of about 1.4–1.5 instead
  of the 1.58 the criterion asks. The changes between refinements 1 and 2 are at most 2.3e-4 (four-layer
  cases) and 1.2e-3 (eight-layer case).

Above f_max/4 (reported only) the S differences grow to 0.027–0.050 at f_max.

**Not established:** agreement with an independent three-dimensional full-wave (FDTD) reference
(|S21| within 0.5 dB and 5° below f_max, ground-via ring modelled as separate vias). The comparison was
not run because the reference's own straight-coaxial self-check did not meet its expected values.

## Limits

- **Not representable:** a port on an inner layer (and so any via with a stub below its exit), and
  backdrilled vias. The eight-layer through-via-with-stub and the backdrilled via of the via model's
  capacitance check are therefore not compared.
- The ground-via ring is an equivalent wall: board-outline cavity resonances, a ring that leaks
  plane-pair modes (above `return_loop`) and the ring's own inductance error (see the [via
  model's limits](via.md#limits)) are outside the model.
- **Agreement with the via model is not full-band.** Below f_max/4 the S-parameters agree within 0.02;
  above it they differ by up to 0.05 at f_max. The low-frequency total capacitance of this path is
  15–20 % above the via model's capacitance minus its end capacitance (4–10 % above the via model's
  full capacitance). The observed mesh-convergence order is about 1.4–1.5, short of the registered ratio
  of 1/3 per refinement.
- Perfect conductors (no conductor loss); dielectric loss tangent constant in frequency.
- Run time and memory grow quickly with `refinement`: on 4 shared cores refinement 2 took 18–98 min for
  21 frequencies and up to about 5 GB; two such runs at once exceeded a 15 GB memory limit.
