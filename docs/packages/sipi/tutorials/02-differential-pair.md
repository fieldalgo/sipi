# 2. Find the width of a 100 Ω differential pair

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/02-differential-pair.md)

[Tutorials](README.md) · Previous: [1. First microstrip](01-first-microstrip.md) ·
Next: [3. Materials and loss](03-materials-and-loss.md)

## Even, odd and differential impedance

Two equal traces side by side carry two modes. `even_odd()` returns both and the
derived differential (`z_diff = 2 z_odd`) and common (`z_common = z_even / 2`)
impedances:

```python
from sipi import coupled_microstrip

def pair(width):
    return coupled_microstrip(width=width, gap=0.2e-3, substrate_height=0.1e-3,
                              eps_r=3.8, thickness=35e-6)

modes = pair(0.15e-3).analyze().even_odd()
print({name: round(value, 2) for name, value in modes.items()})
```

With 0.15 mm traces and a 0.2 mm gap the pair is about 102 Ω differential.
`even_odd()` checks that the two traces really are a symmetric pair and refuses
otherwise; for unequal traces use the forward-current quantity `z_diff_forward`
described in [asymmetric pairs](../asymmetric_pair.md).

## Search for the width

`seek_impedance` changes one parameter between two bounds until the quantity
is within `tolerance` of the target. It then solves once more on a mesh with
`edge_size`, `far_size` and `grade` halved, and accepts the design only if that
refined answer also meets the tolerance:

```python
from sipi import seek_impedance

design = seek_impedance(pair, (0.12e-3, 0.2e-3), 100.0, quantity="z_diff",
                        tolerance=1.0, max_evaluations=12)
print(f"width = {design.parameter * 1e3:.4f} mm, Zdiff = {design.impedance:.2f} ohm, "
      f"refined = {design.refined_impedance:.2f} ohm, solves = {len(design.history)}")
assert abs(design.refined_impedance - 100.0) <= 1.0
```

It finds a width near 0.155 mm. `max_evaluations` counts every field solve,
including the refinement, and the search stops with `GoalSeekError` (keeping
the completed history) rather than returning an unconfirmed width. The bounds
must bracket the target: the impedance at one end must be above it and at the
other below it.

Points to know:

- The gap is held fixed here, so the pitch changes with the width. To keep the
  pitch fixed instead, use a saved goal with `fixed_pitch_m`
  ([templates and design](../design.md#target-impedance)).
- `ImpedanceDesignDocument` saves the same search as JSON, so it can be rerun
  and archived; tutorial 5 shows how saved inputs are run.
- The tolerance applies to the computed value. The value itself has a mesh and
  box error of a few tenths of a percent; tutorial 6 shows how to read it.
