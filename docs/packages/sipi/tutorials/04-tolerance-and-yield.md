# 4. Estimate impedance yield from manufacturing tolerances

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/04-tolerance-and-yield.md)

<span id="tolerance-studies-and-yield"></span><span id="4-tolerance-studies-and-yield"></span>

[Tutorials](README.md) · Previous: [3. Calculate material and metal loss](03-materials-and-loss.md) ·
Next: [5. Save and rerun a calculation](05-saved-inputs-and-receipts.md)

Check how a nominal 50 Ω trace responds to independent 10 µm standard
deviations in etched width and substrate height. This small, seeded study
produces eight impedance results and a confidence interval for the fraction
inside 47.5–52.5 Ω. It shows why eight passing boards do not establish a high
production yield. For your own design, first check the nominal mesh with
[tutorial 6](06-reading-accuracy.md); this study deliberately uses a coarse
mesh to keep the exercise short.

## Sample the manufacturing variation

Etched width and dielectric thickness vary from board to board. An impedance
study draws samples of chosen template parameters, solves every sample and
keeps every row, including the ones that fail:

```python
from sipi.study import ImpedanceStudyDocument

study = ImpedanceStudyDocument("microstrip",
    dict(width=0.35e-3, substrate_height=0.2e-3, eps_r=4.3, thickness=35e-6,
         air_height=2e-3, box_width=4e-3),
    quantity="z0",
    sampling=dict(kind="normal", count=8, seed=7, correlation=[[1, 0], [0, 1]],
                  variables=[dict(name="width", mean=0.35e-3, std=0.01e-3),
                             dict(name="substrate_height", mean=0.2e-3, std=0.01e-3)]),
    mesh=dict(edge_size=20e-6, far_size=0.2e-3, grade=0.2))
result = study.analyze()
for row in result.rows:
    print(f"w {row.parameters['width'] * 1e3:.4f} mm  "
          f"h {row.parameters['substrate_height'] * 1e3:.4f} mm  Z0 {row.impedance:.2f} ohm")
print({key: round(value, 2) for key, value in result.summary.items()})
assert len(result.rows) == 8
```

The study is a saved document: it records the template, every fixed parameter,
the sampling model with its seed, the quantity and the mesh, so the same rows
can be computed again. Other sampling kinds are a one-variable `sweep`, all
`corners` of a box, and independent `uniform` draws
([tolerance studies](../study.md)).

Three choices in this example are deliberate:

- The box (`box_width`, `air_height`) is given explicitly. Otherwise it would
  follow the sampled substrate height, and part of the spread would be a
  change of the numerical box rather than of the board.
- The mesh is fixed and coarse so that the example is quick. For real work use
  the mesh you have checked on the nominal design (tutorial 6); a study reuses
  that mesh for every sample and does not refine each one.
- Eight samples show the interface. A useful study needs many more; the
  confidence bound below shows why.

## Yield with a confidence bound

A yield assessment classifies each row as inside the limits, outside them, or
unresolved (a failed solve or an invalid sample), and gives an exact
(Clopper–Pearson) binomial interval for the yield:

```python
from sipi.yield_assessment import assess_impedance_yield

assessment = assess_impedance_yield(result, minimum=47.5, maximum=52.5,
                                    confidence=0.95, minimum_yield=0.5)
print("pass/fail/unresolved:", assessment.passed, assessment.failed, assessment.unresolved)
print("95 % interval for the yield:", [round(x, 3) for x in assessment.confidence_interval])
print("goal:", assessment.goal_status)
```

With 8 of 8 samples inside ±5 % the observed yield is 100 %, but the 95 %
lower bound is only about 0.63: eight samples cannot show a high yield. The
goal of 50 % passes because the lower bound is above it. Unresolved rows are
never dropped; they widen the interval instead. The interval covers sampling
only, not mesh error, material uncertainty or a wrong input distribution
([impedance yield](../yield.md)).

`assess_impedance_yield` reuses the computed study. To save the study and the
limits together as one input, use `ImpedanceYieldDocument`; tutorial 5 shows
how a saved input is run.
