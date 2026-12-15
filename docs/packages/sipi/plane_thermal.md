# Power plane temperature (electro-thermal iteration)

[한국어](../../locales/ko/pages/packages/sipi/plane_thermal.md) · [Power planes](overview.md#power-planes-dc-voltage-drop-ir-drop) · [DC voltage drop guide](../../power-plane-drop.md)

Copper resistivity rises with temperature. A plane that carries a large current
heats up, drops more voltage and heats further. `PowerPlane(..., thermal=PlaneThermal(...))`
adds that feedback to the DC voltage-drop solve. It returns the nodal temperature
together with the voltage and current density. Without `thermal` the plane
solves exactly as before.

The model is in `sipi.plane_thermal` and is not exported from `sipi`.

## Model

Electric and thermal problems share one mesh of the copper:

```text
electric:  div(sigma(T) t grad V) = 0,      sigma(T) = sigma0 / (1 + alpha (T - T0))
heat:      -div(k t grad T) + h (T - T_a) = sigma(T) |grad V|^2 t        [W/m^2]
```

- `sigma0` is `PowerPlane.conductivity`, valid at the reference temperature `T0`.
  The resistivity is linear in temperature, `rho = rho0 (1 + alpha (T - T0))`.
- The heat model is **layer-averaged**: the temperature is uniform through the
  copper thickness `t`. `h` (W/(m² K)) lumps every path from the plane to an
  ambient at `T_a`, per unit area: for example, down through the dielectric to a
  heat sink plus convection from the top.
- Each triangle uses the mean of its three nodal temperatures for `sigma`.
- The outline, holes and terminal contacts are insulated unless a terminal's
  temperature is fixed with `terminal_temperatures`.

The iteration is a fixed-point (Picard) iteration. From `T`, it solves the electric
problem at `sigma(T)` and then the heat problem with that Joule heat, `H(T)`. It
stops when the largest `|H(T) - T|` is below `tolerance + 1e-12 max|T|`.
Otherwise it continues from `T + relaxation (H(T) - T)`. The returned temperature
is `H(T)`, and the returned electric solution is the one at `sigma(T)`. Joule heat
and outgoing heat therefore balance to solver precision.

With fixed sink currents the iteration contracts by a factor `q`, the Joule heat
gained per kelvin divided by the heat lost per kelvin. On a uniform strip with
insulated contacts, `q = alpha rho0 J² t / h` exactly. The iteration converges
when `q < 1`. At `q >= 1` there is no steady state (thermal runaway).

## Use

```python
from sipi import PowerPlane, Sink, Source, edge, rectangle_outline
from sipi.plane_thermal import PlaneThermal

thermal = PlaneThermal(heat_transfer_coefficient=15.0,  # W/(m^2 K)
                       ambient_temperature=298.15,      # K
                       thermal_conductivity=390.0)      # W/(m K), copper
plane = PowerPlane(rectangle_outline(0, 0, 60e-3, 2e-3), 35e-6,
                   sources=[Source("in", edge((0, 0), (0, 2e-3)), 1.0)],
                   sinks=[Sink("out", edge((60e-3, 0), (60e-3, 2e-3)), 3.0)],
                   thermal=thermal)
result = plane.solve()
print(result.temperature.max() - 273.15, "°C hottest")
print(result.drop("out") * 1e3, "mV")
print(result.thermal.iterations, result.thermal.biot_number, result.thermal.spreading_length)
```

| `PlaneThermal` input | Unit | Default |
| --- | --- | --- |
| `heat_transfer_coefficient` h | W/(m² K), ≥ 0 | required |
| `ambient_temperature` T_a | K | required |
| `thermal_conductivity` k | W/(m K), > 0 | required |
| `temperature_coefficient` α | 1/K | 3.93e-3 (annealed copper at 20 °C, the 100 % IACS value) |
| `reference_temperature` T0 | K | 293.15 (20 °C, where `COPPER_CONDUCTIVITY` holds) |
| `terminal_temperatures` | {terminal name: K} | none (all contacts insulated) |
| `initial_temperature` | K | T_a |
| `tolerance` | K, > 0 | 1e-6 |
| `relaxation` | in (0, 1] | 1 |
| `iteration_limit` | count | 100 |

Temperatures must lie in 200–1000 K. A value such as 25 or 85 (degrees Celsius)
is refused. With `h = 0` at least one terminal temperature must be fixed.

The result gains `temperature` (N,) K at the nodes, `element_conductivity` (T,) S/m
and `thermal`, a `PlaneThermalReport`:

| Field | Meaning |
| --- | --- |
| `iterations`, `history` | solves done; the largest `\|H(T) - T\|` (K) of each |
| `residual_temperature` | the last entry of `history` (K) |
| `joule_power`, `cooling_power` | W generated, W leaving through h |
| `terminal_heat` | {name: W} leaving through each fixed-temperature contact |
| `biot_number` | `h t / k` |
| `spreading_length` | `sqrt(k t / h)` in m (inf for h = 0) |

`result.temperature` can be passed directly to the
[electromigration indicator](electromigration.md):
`plane_electromigration(result, parameters, reference, temperature=result.temperature)`.

If the temperature leaves 200–1000 K, the resistivity factor reaches zero or the
iteration limit is reached, `PlaneThermalConvergenceError` is raised with
`history` and `last_temperature`, and no result is returned. Leaving the range
means that the steady temperature is above 1000 K or that there is no steady
state. On a uniform strip the rise is `q / (1 - q) (1/alpha + T_a - T0)`, so `q`
above about 0.73 already exceeds 1000 K. Near `q = 1` the iteration slows down
in proportion to `1 / (1 - q)`.

## Limits

The layer-averaged model is an approximation. Its validity range is:

- **Through-thickness Biot number** `h t / k` well below 1 (for example ≤ 0.1).
  Copper planes satisfy this easily: h = 1000 W/(m² K), t = 35 µm, k = 390 W/(m K)
  gives 9e-5. The report includes the number.
- **In-plane spreading length** `sqrt(k t / h)`, how far heat travels in the copper
  before it leaves through h, compared with the plane and pattern widths. h stands
  for a one-dimensional thermal resistance through the dielectric. Lateral spreading
  inside the dielectric is ignored, which is fair when the copper features are much
  wider than the dielectric is thick. With 35 µm copper, k = 390 and h = 15 the
  spreading length is 30 mm. Heat then spreads across a typical plane, so the
  layout of other copper and of the board matters more than this single-plane
  model includes.

Outside these conditions, treat the result as an approximation. Also not modelled:
`k(T)` (constant k), radiation, heat through vias and other layers, several
planes, transient heating, and resistivity laws other than linear. There is no
saved JSON document for the plane; the model is Python only.

## Validation (`tests/sipi/test_plane_thermal.py`)

The criteria were registered before implementation. Measured on 2026-12-15 on
Linux x86_64 with Python 3.13 and the pinned engine. The strip is 2 mm wide and
35 µm thick, with σ0 = 5.8e7 S/m, α = 3.93e-3 /K, T0 = 293.15 K, k = 390 W/(m K)
and T_a = 298.15 K. The source is on one end and the load on the other, so
`J = I/(w t)`, and with `θ = T − T_a` the heat equation becomes
`−k t θ'' + (h − a) θ = c`, with closed-form solutions.

| Case | Reference | Criterion | Measured |
| --- | --- | --- | --- |
| Strip 60 mm, 3 A, h = 15, both contacts at T_a (cosh profile) | closed form | finest mesh nodal T error ≤ 1e-3 of the peak rise, drop ≤ 1e-4, order ≥ 1.5 | 2.0e-6, 1.6e-7, orders 1.85 and 1.89 |
| Strip 60 mm, 6 A, h = 0, both contacts at T_a (cos profile) | closed form | as above | 5.6e-6, 2.7e-6, orders 2.07 and 1.99 |
| Strip 20 mm, 3 A, insulated, q = 0.1 and 0.5 | uniform `θ = c / (h − a)` | 1e-8 | ≤ 1.6e-12 (T), ≤ 1.7e-12 (drop) |
| Iteration rate, uniform strip, q = 0.5, relaxation 1 and 0.5 | `1 − ω (1 − q)` | 1e-6 | ≤ 1.9e-12 |
| Iteration rate, 60 mm strip with fixed contacts, h = 0 | `q1 = a / (h + k t π²/L²)` = 0.4656 | 1 % | ≤ 0.008 % |
| q = 1.2 | thermal runaway | error, no result | raised |
| α = 0 | the solve without `thermal`; one linear heat solve | 1e-12 | met |
| Without `thermal` | the arrays before this model was added | byte-identical | identical (in the recorded environment) |
| Energy | Joule heat = cooling + contact heat; Σ V I = Joule loss | 1e-9 | met |
| Temperature handed to `plane_electromigration` | direct evaluation | bit-identical | identical |

A uniform strip at q = 0.9 was also registered. Those rows are registered, not
decidable: the input is outside the accepted range (steady rise 2335 K, about
2633 K, above the 1000 K limit), and the plane is refused. The q = 0.7 rows and a
q = 0.9 refusal test were added after the results and are not part of the
registered verdict. The registered fault injections were all caught except two: using the first
node instead of the mean element temperature, which the strip cases do not
resolve, and passing a uniform element conductivity without a thermal model,
which gives byte-identical results.

A comparison with galerkin's own σ(T) Joule iteration (h = 0, same mesh) agreed
to 1.2e-10 of the temperature rise. It shares the engine's assembly and is not an
independent check.
