# 6. Check mesh and boundary sensitivity before accepting impedance

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/06-reading-accuracy.md)

<span id="reading-the-accuracy-of-a-result"></span><span id="6-reading-the-accuracy-of-a-result"></span>

[Tutorials](README.md) · Previous: [5. Save and rerun a calculation](05-saved-inputs-and-receipts.md) ·
Next: [7. Compute a line network](07-line-s-parameters.md)

Before accepting an impedance target or a tolerance study, check how much the
answer changes with the numerical setup. Use the 0.35 mm microstrip from
[tutorial 1](01-first-microstrip.md) to compare the default mesh, a finer mesh,
and different outer boundaries. You will distinguish those sensitivities from
the errors measured against independent reference solutions. Material and
metal models introduce a separate uncertainty that mesh refinement cannot
remove.

## Mesh

Solve once with the default mesh and once with all three mesh sizes halved:

```python
from sipi import microstrip

def section():
    return microstrip(width=0.35e-3, substrate_height=0.2e-3, eps_r=4.3, thickness=35e-6)

cs = section()
default = cs.mesh_settings()
z_default = cs.analyze().z0
halved = {key: default[key] / 2 for key in ("edge_size", "far_size", "grade")}
z_refined = cs.analyze(**halved).z0
z_corner = cs.analyze(corner_size=default["edge_size"] / 4).z0
print(f"default {z_default:.3f}  halved {z_refined:.3f}  "
      f"difference {100 * (z_default / z_refined - 1):+.3f} %")
print(f"corner_size = edge_size/4: {z_corner:.3f}")
```

The default is about 0.13 % below the refined answer. That difference is a
**sensitivity**, not the error. In independent comparisons (against an
independent finite-element solution and Cohn's exact stripline formulas) the
default Z0 was **always low**: by about 0.1–0.53 % for zero-thickness
conductors and by 0.12–0.24 % for 35 µm traces. In the first of those
comparisons the error was about 1.4–1.8 times the default/refined difference.
For those tested sections the difference underestimated the error and the
reference value lay above both answers. The sign and ratio are observations
from those comparisons, not guaranteed bounds for a new geometry; use an
independent reference or a convergence study when that distinction matters.

The `corner_size` option refines only at the trace corners, where the error
comes from. `corner_size = edge_size / 4` roughly halved the error for about
1.3 times the nodes and 1.6 times the time in those comparisons. Details and
tables: [default mesh against independent references](../default-mesh.md#default-mesh-against-independent-references).

## Box truncation

The field is solved in a finite box. Open (insulating) walls pull Z0 and εeff
up; grounded walls pull them down. The template boxes changed on 2026-11-28
from rule `v1` (20 h wide, 10 h of air for a microstrip) to the larger `v2`
(80 h × 40 h). Compare them, and compare open with grounded walls:

```python
from sipi import CrossSection
from sipi.templates import box_rule

with box_rule("v1"):
    small = section()
z_v1 = small.analyze().z0
grounded = CrossSection(cs.layers, cs.traces, cs.width, top="ground", sides="ground")
z_grounded = grounded.analyze().z0
print(f"v1 box {small.width * 1e3:.1f} x {small.height * 1e3:.2f} mm: {z_v1:.3f} "
      f"({100 * (z_v1 / z_default - 1):+.2f} %)")
print(f"v2 box, grounded walls: {z_grounded:.3f} ({100 * (z_grounded / z_default - 1):+.2f} %)")
assert z_v1 > z_default > z_grounded
```

The old v1 box reads about 0.7 % high here. With the v2 box, open and grounded
walls differ by about 0.1 %, so the true open-space value lies between them.
Across the template families, v2 boxes left at most about +0.1 % in εeff against
an extrapolated unbounded box ([templates and design](../design.md)). Saved
documents keep the boxes of their version: `sipi.template-section/1` and the
existing design and study documents rebuild v1 boxes, so their stored results
do not change. Set `box_width` and `air_height` explicitly when the box must not
depend on a rule.

## Materials and metal

Mesh and box errors can be measured; the model of the materials cannot be
checked by the solver. Typical limits:

- A dielectric model is only as good as its data: a data-sheet εr and tan δ at
  one frequency, spread over a band by a causal model, is an assumption
  ([dielectrics](../dielectrics.md)).
- Conductor loss from boundary panels at the default 64 panels per edge was
  0.23–0.46 % high against an independent finite-element solution on two
  sections; the difference fell steadily at 128 and 256 panels per edge
  ([default panel lines](../default_line.md)).
- The older P1 volume-mesh surface currents (`current_method: "volume-p1"`)
  converge slowly and were 12–19 % below the panel value with the default mesh
  on the measured sections; use the default panel method where it applies
  ([line models](../line_model.md#choosing-the-conductor-current-method)).

## A checklist

1. Compare the default mesh with all sizes halved, or with `corner_size`.
   In the comparisons above, the reference Z0 was above both and the error
   was about 1.4–1.8 times their difference. Check convergence for your own
   geometry instead of treating that observed ratio as an error bound.
2. Compare open and grounded walls, or double the box. The open/grounded
   difference is about 0.1 % for this microstrip with the v2 box; measure it
   for the section you intend to use.
3. Write the mesh, box and material model you used into a saved input
   (tutorial 5), so that the check can be repeated.

The [overview](../overview.md) lists the analytical checks SIPI is tested
against and their observed errors.
