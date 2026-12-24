# Finite-thickness default mesh validation

[한국어](../../locales/ko/pages/packages/sipi/default-mesh.md)

[Cross-section API and limits](overview.md)

The default corner target is the minimum of layer thicknesses, trace widths and
inter-trace gaps divided by 100, capped at each positive conductor thickness
divided by 10. The old rule included conductor thickness in the /100 minimum.
The interior of a solid conductor is excluded from the electrostatic mesh;
refining to thickness /100 everywhere near the trace was unnecessarily costly
for the cases below. This change does not alter the solver or explicit options.

## Reproduction and criteria

Run from the repository root with the development environment installed:

```sh
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/sipi
```

`test_default_mesh.py` compares default and refined solutions for 0, 5, 35 and
105 µm copper in a microstrip (h = 1 mm, w = 1 mm, εr = 4.3, box width 40 mm,
air height 20 mm). Refinement halves edge_size, far_size and grade together.
Z0 and εeff must differ by at most 0.5 %. A homogeneous coupled stripline with
35 µm copper also checks C/C0/L and even/odd/differential/common impedances at
0.5 %. Its width/gap/plane spacing are 0.4/0.1/1 mm, εr = 4 and box width 6 mm.
The 35 µm microstrip must use less than half the old default's node count.
The pre-existing analytical V1–V5 tests retain their original tolerances.
Mesh agreement is a sensitivity check, not proof of exact accuracy.

Measured on 2026-10-30 KST, Linux, Python 3.12.14, NumPy 2.5.4, SciPy 1.18.1:
all 36 SIPI tests passed. These are source tests; installed-package and other
platform results must be checked separately in CI.

## Representative cost

For the 35 µm microstrip above, with one OpenBLAS thread:

| Setting | Nodes | Z0 (Ω) | εeff | Mesh time (s) |
|---|---:|---:|---:|---:|
| Old default, edge 0.35 µm | 38,266 | 70.303901 | 3.064522 | 7.12 |
| New default, edge 3.5 µm | 12,034 | 70.275092 | 3.065323 | 2.56 |
| New default with all three settings halved | 28,716 | 70.353904 | 3.065071 | 5.05 |

Node count fell by 68.6 %. New-default/refined Z0 differs by 0.112 % and εeff
by 0.0083 %. Times are single-host observations, not a performance guarantee.
The thinner 5 µm case is still expensive: the thickness cap is deliberately
retained to resolve its side faces. This does not establish browser performance.

## Independent comparison

A private research reproduction compared the new default against historical
scikit-rf 2.2.0 (BSD-3-Clause) Hammerstad–Jensen `MLine` outputs generated on
2026-10-26. The reference tool was **not rerun** for this change. Settings:
`disp='none'`, `diel='frequencyinvariant'`, `rho=0`, `rough=0`; compare the
quasi-static `zl_eff` and `ep_reff`, with the finite-thickness correction enabled.
The new default was run for w/h = 0.25, 0.5, 1, 2, 4; εr = 4.3 and 9.8;
h = 1 mm; t = 35 µm; box width 40h and air height 20h.

Differences across those ten cases: Z0 −0.194 to +0.123 %, εeff +0.233 to
+0.652 %. These are report-only comparisons of different discretizations and
thickness approximations. The analytical acceptance tests are independent of
these values. These checks do not establish accuracy outside the tested cases.

## Default mesh against independent references

The 0.5 % default/refined criterion above is a **sensitivity** check: it
bounds how much the answer moves when the mesh is refined, not how far the
default answer is from the exact one.

An independent comparison on 2026-11-28 ran the default mesh against an
independent scikit-fem 12.0.2 P2 solution and against Cohn's exact conformal
maps. The default Z0 was **low in every case, by 0.13 to 0.52 %**. Three
zero-thickness sections exceeded 0.5 %: a stripline Z0 (−0.513 %) and the
Zdiff of two coupled sections (−0.511 % and −0.520 %). In those comparisons
the error against the reference was about **1.4 to 1.8 times** the
default/refined difference.

A reproduction for this page on Cohn's zero-thickness striplines (`b = 1 mm`
between two grounds, trace at `b/2`, box width `12 b`; single lines with
`εr = 4` and `w/b` 0.25, 0.5, 1, 2; coupled pairs with `εr = 3.5` and
`(w/b, s/b)` (0.4, 0.3), (0.2, 0.1), (1, 0.2)) gave, with the default mesh,
Z0 or Zdiff −0.18 to −0.44 % against default/refined differences of 0.12 to
0.29 %: ratios 1.47 to 1.67, all low. Linux, Python 3.13, NumPy 2.5.5,
SciPy 1.18.1, one OpenBLAS thread.

Read the default/refined difference as a lower estimate of the error, not as
the error. For zero-thickness strips expect the default Z0 to be low by up to
about twice that difference, and refine or use the option below when that is
too much. These are observations on the listed sections, not an error bound.

### Option for zero-thickness strip ends (not the default)

The error is concentrated at the strip edges, where the field is singular.
The existing `corner_size` option refines only at trace corners. Measured on
the same seven sections (nodes relative to the default mesh):

| Mesh options | Z0 / Zdiff error | Nodes |
|---|---:|---:|
| default | −0.18 to −0.44 % | 1 |
| `edge_size`, `grade`, `far_size` halved | −0.06 to −0.17 % | 3.7–3.9× |
| `corner_size = edge_size / 4` | −0.08 to −0.22 % | 1.2–1.6× |
| `corner_size = edge_size / 8` | −0.06 to −0.19 % | 1.4–1.9× |
| `corner_size = edge_size / 4`, `grade = 0.075` | −0.04 to −0.11 % | 3.1–4.6× |

`edge_size` is the resolved default (`cs.mesh_settings()["edge_size"]`).
`corner_size = edge_size / 4` roughly halves the error for less than half the
cost of a full refinement step. This is a proposal: the default mesh, saved
document versions and recorded values are unchanged. This first study covered
only these zero-thickness striplines; the templates and 35 µm traces follow.

### Across templates and 35 µm traces

A later independent comparison ran the default mesh of the templates, with
their default boxes, against independent reference solutions. The default
answer was **always low**: zero-thickness conductors by about **0.1 to
0.53 %**, 35 µm traces by about **0.12 to 0.24 %**. With
`corner_size = edge_size / 4` the error was **−0.06 to −0.22 %**, at a cost
over the templates of a median **1.27 times** the default node count and a
median **1.6 times** the default run time.

```python
from sipi import microstrip

section = microstrip(width=.5e-3, substrate_height=1e-3, eps_r=4.)
settings = section.mesh_settings()
field = section.mesh(**settings, corner_size=settings["edge_size"] / 4)
```

The option is not the default because of that cost: for most of these
sections the default error is already below the 0.5 % sensitivity criterion,
and changing the default would change every recorded default-mesh value.
Use it when an error of up to about half a percent, always low, is too much,
especially for zero-thickness strips and tight coupled gaps. These are
observations on the compared sections, not an error bound; check refinement
on new geometries.

### Grade and corner options on finite-thickness conductors

A follow-up independent study asked whether a different default could bring
the finite-thickness error to 0.10 % or less at a bounded cost. Its target and
cost limits were registered before the results.

- Error: eight reference sections with finite thickness (striplines with
  `w/b` 0.25 and 2 at 35 µm and 0.5 at 70 µm; a coupled stripline 0.4/0.3 at
  35 µm, Zdiff; microstrips with `w/h` 0.5 at 35 µm and 1 at 70 µm; a coupled
  microstrip 1/1 at 35 µm, Zdiff; a grounded coplanar line at 35 µm; the
  microstrip and coplanar boxes eight times the v1 default), 15 finite-thickness
  and 16 zero-thickness quantities. References are Cohn's exact solutions or an
  independent FEM solution (scikit-fem 12.0.2) refined twice (the grounded
  coplanar line once), not SIPI's own refinement.
- Cost: 72 templates with typical inputs, 35 µm conductors and the v2 default
  boxes, relative to the default mesh. This is a different set from the error
  columns. Time is the shorter of two runs in the same process.

| Mesh options | Finite thickness | Zero thickness | Nodes, median / max | Time, median / max |
|---|---:|---:|---:|---:|
| default (`grade` 0.15) | −0.239 to −0.067 % | −0.530 to −0.106 % | 1 / 1 | 1 / 1 |
| `grade` 0.12 | −0.192 to −0.051 % | −0.425 to −0.089 % | 1.27 / 1.34 | 1.33 / 1.60 |
| `grade` 0.10 | −0.161 to −0.042 % | −0.405 to −0.076 % | 1.56 / 1.72 | 1.68 / 2.09 |
| `grade` 0.075 | −0.132 to −0.032 % | −0.377 to −0.065 % | 2.19 / 2.58 | 2.43 / 3.14 |
| `far_size` halved | −0.239 to −0.067 % | −0.531 to −0.106 % | 1.03 / 1.37 | 1.05 / 1.50 |
| `corner_size = edge_size / 2`, `grade` 0.10 | −0.106 to −0.029 % | −0.229 to −0.049 % | 1.86 / 2.19 | 2.20 / 2.86 |
| `corner_size = edge_size / 4`, `grade` 0.10 | −0.080 to −0.023 % | −0.145 to −0.033 % | 2.16 / 2.83 | 2.89 / 4.27 |
| `edge_size`, `far_size`, `grade` halved | −0.077 to −0.020 % | −0.199 to −0.039 % | 3.79 / 3.88 | 4.70 / 5.87 |

The default row reproduces the earlier comparison on the same reference
sections to three decimals, so the `corner_size = edge_size / 4` result above
(without a grade change) continues from it. Every option left Z0 low in every
case. Neither a smaller grade nor corner refinement alone reached 0.10 %: the
finite-thickness error also comes from the 90° conductor corners, and only the
two together did. `corner_size = edge_size / 4` with `grade` 0.10 comes close
to one full refinement step for about 60 % of its time; a smaller `far_size`
changed nothing. Mesh generation is a median 89 % of the default run time. In
the full refinement row, twelve conformal-coated templates passed the
300,000-point mesh limit.

The default is unchanged. No option met both the accuracy target and the cost
limits registered beforehand: only `grade` 0.12 and halved `far_size` stayed
within the cost limits, and neither reached 0.10 %. Changing the default would
also change saved results: a saved document that does not write `grade` would
give a different answer when solved again (template Z0 +0.041 to +0.185 %,
median +0.070 %, for the grade change), template documents record the resolved
`grade` 0.15, omitting `corner_size` is defined to give the original mesh, and
`corner_size` is not a key of a saved cross-section document. A new default
therefore needs new document versions.

## When you need more precision

The default Z0 is low by up to about 0.24 % with finite-thickness conductors
and about 0.53 % with zero-thickness strips on the sections above. When that
is too much:

- From Python, refine the corners and the grade together; this cut the
  finite-thickness error to −0.023 to −0.080 % for about 2.2 times the nodes
  and 2.9 times the time (at most 2.8 and 4.3 times):

  ```python
  settings = section.mesh_settings()
  meshed = section.mesh(**dict(settings, grade=0.10), corner_size=settings["edge_size"] / 4)
  parameters = meshed.line_parameters()
  ```

- In a saved cross-section document, which cannot record `corner_size`,
  save explicit `edge_size`, `far_size` and `grade` halved from the resolved
  default: about 3.8 times the nodes and 4.7 times the time, and large or
  conformal-coated sections can pass the 300,000-point limit.
- Either way the answer is still low; these are observations on the listed
  sections, not an error bound. Check refinement on new geometries.

### Point limit on refined meshes

meshine refuses a mesh of more than 300,000 points (`MeshSizeLimitError`).
That is SIPI's default limit. A refined mesh that passes it gives no refined
answer:

- `CrossSection.mesh` raises `MeshSizeLimitError` with SIPI's explanation of
  the settings ([model](overview.md#model)).
- The optional accuracy estimate returns `status: failed` and keeps the base
  result ([checks and cost](accuracy.md#checks-and-cost)).
- An impedance goal fails with `GoalMeshSizeLimitError`
  ([failure and budgets](execution.md#failure-and-budgets)).

A comparison on 2026-12-15 measured how often this happens and what the
refined answer would have been. It covered all 76 templates with typical
inputs, 35 µm and zero-thickness conductors, and the catalog (v1) boxes closed
with ground walls. The reference was NGSolve 6.2.2608, run in a separate
environment and converged to 2e-5. SIPI was refined with `edge_size`,
`far_size` and `grade` divided by 4; a section that passed the limit was
divided by 2 instead.

| Refined meshes | Within the limit | Limit lifted in a separate research process |
|---|---|---|
| Sections with a refined answer at /4 | 73 of 147 | 147 of 147 |
| Sections with no refined answer | 12 (conformal-coated coplanar, 35 µm) | 0 |
| Quantities within 0.1 % of the reference | 441 of 484 | 484 of 484 |
| Largest refined − reference | 0.111 % (at /2) | 0.085 % |
| Largest refined mesh | 300,000 points | 1.55 million points, 367 s, 4.3 GiB |

- The 12 conformal-coated coplanar templates (single, coupled and asymmetric
  coupled; with or without a lower ground and layered) have 86,000–102,000
  points on the default mesh. Refined /4 with the limit lifted, they were
  within 0.009 % of the reference.
- The 3 quantities above 0.1 % were zero-thickness layered unbacked coplanar
  lines refined only /2. Their error fell from about −0.29 % (default) to
  −0.11 % (/2) and −0.04 % (/4) as the mesh was refined. The cause was the
  coarser mesh, not the model.
- These numbers come from a research run on Linux with 4 CPUs and 15 GB. The
  limit was lifted only inside that process; SIPI itself still stops at
  300,000 points. The larger v2 default boxes need more points than the v1
  boxes used here.

With the catalog's starting values and the v2 default boxes, as the web app
builds a new design, `tools/point_limit/measure.py` measured the default mesh
and the accuracy estimate's refinement (`edge_size`, `far_size` and `grade`
halved) with the limit lifted (2026-12-15, Linux, one BLAS thread, results in
`tools/point_limit/results/`):

| Templates | Default mesh, points | Refined (/2), points | Refined, s | Peak memory |
|---|---:|---:|---:|---:|
| 63 others | 2,800–59,000 | 11,000–223,000 | 0.7–51 | 0.1–0.6 GiB |
| 12 conformal-coated coplanar | 114,000–134,000 | 441,000–512,000 | 61–101 | 0.9–1.2 GiB |

- No default mesh passed the limit. The refinement passed it on exactly the 12
  conformal-coated coplanar templates; with the limit lifted they finished in
  at most 101 s and 1.2 GiB.
- `cutout_reference_microstrip` was refused before meshing: its catalog
  starting values put two faces closer than the mesher can separate (as in
  the [web cost](web_cost.md) measurement).

The same measurement ran on the GitHub runners through the manual
`Platform fingerprint` workflow with `point_limit` (2026-12-18, run
50351717153 on `9512866`, installed wheels, engine `668d7a5`, Python 3.13.17,
one BLAS thread). The results are in `tools/point_limit/results/`. For the 12
conformal-coated coplanar templates, the refined mesh measured:

| Runner | Refined (/2), points | Refined, s | Peak memory |
|---|---:|---:|---:|
| ubuntu-latest (x86-64, 4 CPUs) | 441,000–512,000 | 55–83 | 0.9–1.1 GiB |
| windows-latest (x86-64, 4 CPUs) | 441,000–512,000 | 76–109 | 0.8–1.0 GiB (re-run) |
| macos-15 (arm64, 3 CPUs) | 441,000–512,000 | 66–112 | 1.4–1.9 GiB |

- Linux and Windows gave the same default and refined point counts for all 76
  templates. These also equal the 2026-12-15 measurement above.
- macOS gave slightly different point counts for 75 templates, at most 0.4 %
  and a median 0.07 % from Linux. The 76th, `cutout_reference_microstrip`, was
  refused before meshing on every runner. The difference is reported as
  measured; it does not change any verdict. Its cause is the one in
  [Known platform mesh difference](../../../workbench/BROWSER_DRIVERS.md#known-platform-mesh-difference-macos-native):
  for the same input points, SciPy's Delaunay triangulation (Qhull) on macOS arm64
  returns a different triangulation, a different diagonal where four points lie
  exactly on one circle or the same triangles in a different order, and the
  mesh follows it. A per-step record of three templates (Platform fingerprint
  run 50455400355, 2026-12-19) found the first difference there in each.
- On every runner the refinement passed the limit on the same 12 templates.
- The earlier run 50339819050 on `9111d4d` gave the same point counts on
  Linux and on macOS as this one.
- Windows peak memory was not recorded in that run: the tool's memory call
  failed on every case. After the fix in `tools/point_limit/measure.py`, the
  re-run 50431137340 on `c4f44cb` (2026-12-19) measured 0.8–1.0 GiB on
  Windows. It gave the same point counts as run 50351717153 on every runner.
- In that earlier run the Windows result was lost: the tool failed after
  measuring, while writing the file. That is fixed in `measure.py` as well.

When a refined mesh passes the limit, refine one setting at a time as the
error message suggests, check the default mesh against a coarser refinement
(/2) that fits, or raise the limit from Python or the command line:

```python
from sipi import CrossSectionDocument
from sipi.accuracy import estimate_accuracy

meshed = section.mesh(**dict(settings, grade=0.075), max_points=2_000_000)
report = estimate_accuracy(CrossSectionDocument(section), max_points=None)   # None: no limit
```

```sh
sipi run input.json --diagnostic accuracy --max-points none
```

- `max_points` is an integer of at least 1, or `None` (no limit). It is
  accepted by `CrossSection.mesh`, `estimate_accuracy`, `seek_impedance`,
  `execute_saved` and `SavedExecutionRequest.run`, and by `sipi run
  --max-points N|none`. Without it, every call is the same as before.
- It applies to cross-section meshes. Inside `estimate_accuracy`,
  `seek_impedance` and `execute_saved` it applies to every cross-section mesh
  of that call.
- A mesh that fits is the same under any limit; the limit only decides when a
  larger mesh is refused. It is therefore not part of a saved input, a request
  identity or a receipt's controls. An accuracy report records it under
  `discretization.mesh.max_points` when it was given.
- `None` or a value above 300,000 issues `MeshPointLimitWarning`. Memory and
  time grow with the point count: plan for the sizes in the tables above, and
  more for larger boxes or finer settings.
- The browser calculator keeps the 300,000-point limit, also for interactive
  calculations. The browser runs in WebAssembly memory of at most 4 GiB, and a
  162,000-point lossy line already used 1.4 GiB there ([web cost](web_cost.md)).
  The local UI (desktop application) runs interactive impedance calculations,
  width searches and tolerance studies without the limit and warns above
  300,000 points; its other calculations keep it.

### Thin layers and the point limit

The default `edge_size` takes the smallest layer thickness, trace width or gap
/ 100. A thin layer, such as a 0.55 µm oxide under a coplanar line, then sets
the edge size near every trace: 5.5 nm there, more than 300,000 points. When a
layer thickness set the default and that mesh passes the point limit (meshine's
300,000 or a larger `max_points`), `CrossSection.mesh` builds it once more with
each layer counted at thickness / 10, as a trace thickness is, and issues
`ThinLayerMeshWarning` naming both sizes. The layer's own boundaries, which the
mesh keeps, resolve it locally. On that oxide line (500 µm silicon, 10 µm strip,
6.6 µm gaps, 0.2 µm aluminium) the rebuilt mesh had 243,739 points and its
εeff differed by 0.04 % from an explicit 0.1 µm `edge_size`.

- A mesh that fits is unchanged, bit for bit, and issues no warning;
  `mesh_settings()` still reports the first rule.
- An explicit `edge_size`, a lower explicit `max_points` and a default set by
  a trace width, gap or thickness refuse as before.
- If the rebuilt mesh does not fit either, the first refusal and its message stand.
- Pass `edge_size` to choose the size yourself, and refine to check convergence.

For new geometries, check mesh refinement and box truncation independently.
The rule is not an adaptive error estimator and does not cover every clearance,
material contrast or fabrication geometry.
