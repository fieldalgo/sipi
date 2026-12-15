# Saved impedance goals with explicit corner resolution

[한국어](../../locales/ko/pages/packages/sipi/corner_goal_document.md)

`CornerImpedanceDesignDocument` saves a bounded impedance design together with
its separate corner target. The strict `sipi.corner-impedance-design/1` JSON
contains exactly `schema`, `design` and `corner_size`. The nested design retains
its original version 1–4 contract, units, geometry or material variable,
quantity, tolerances and evaluation budget. The corner target is in metres;
it must be finite, positive and no larger than the resolved edge size.

```python
from sipi import ImpedanceDesignDocument, CornerImpedanceDesignDocument
from sipi.execution import normalize_saved

design = ImpedanceDesignDocument(
    'stripline', dict(width=.0006, plane_spacing=.002, eps_r=4.,
                     thickness=.0004, box_width=.008),
    variable='width', bounds=[.00055, .00065], target=44.3,
    tolerance=.1, search_tolerance=.025, max_evaluations=12,
    mesh=dict(edge_size=1e-5, far_size=.0002, grade=.15))
saved = CornerImpedanceDesignDocument(design, corner_size=2.5e-6)
assert normalize_saved(saved.dumps()) == saved.dumps()
# result = saved.solve()
```

Loading and normalizing validate inputs without a field solve. Accessors return
detached snapshots. Solving calls [the explicit corner goal](corner_goal.md):
it retains the selected input and halves edge, far, grade and corner controls
for the mandatory refinement check. Both requested and refined residuals must
meet their original tolerances. This is a bounded one-variable search, not a global optimization.

The common saved executor, request, execution record and project accept this
schema. The host evaluation budget is checked before solving. A complete result
contains the selected corner-section document and refinement history. Failed
searches retain their typed history; a mesh-limit failure also retains the
failed input, stage, attempt count and original cause. Reopening a record does
not rerun a field. Editing the corner target invalidates the current result
while retaining historical records. Supply actual artifact hashes when saving
a run; an input document alone does not identify the numerical build.

Existing design and cross-section schemas continue to reject a corner key in
their mesh dictionaries. Use this explicit wrapper for a reproducible corner
goal. Actual width/material searches reproduce the direct API results exactly;
transport tests reuse those measured results explicitly. These checks do not
establish every geometry's convergence, outer-domain independence, conductor
loss accuracy or new platform support.

## Version 2: nested designs with a refinement policy

`sipi.corner-impedance-design/2` has the same three keys and nests
impedance design versions 5 and 6 (`search_tolerance_ohm`, and the v2 default
template boxes of version 6). Its nested `refinement` policy must be
`check`: it repeats the version 4 search and the corner refinement check, so a
version 2 document gives the same history, result and failed receipt as the
same inputs saved as version 1. The `root` policy is refused before any field
solve, because a refined-mesh root with the corner snapshot is not defined;
save the design with the `check` policy, or solve the nested design without a
corner target.

The constructor writes version 2 only when the nested design is version 5 or
6, so a nested version 1–4 design still writes version 1 byte for byte.
Version 1 refuses a nested version 5 or 6 and version 2 refuses a nested
version 1–4.

```python
from sipi import ImpedanceDesignDocument, CornerImpedanceDesignDocument
from sipi.execution import normalize_saved

design = ImpedanceDesignDocument(
    'microstrip', dict(width=.00038, substrate_height=.0002, eps_r=4.3,
                       thickness=3.5e-5),
    variable='width', bounds=[.0003, .00046], target=50., tolerance=.1,
    search_tolerance=.025, max_evaluations=12,
    mesh=dict(edge_size=1e-5, far_size=.0002, grade=.15),
    refinement=dict(policy='check'), box_rule='v2')
saved = CornerImpedanceDesignDocument(design, corner_size=2.5e-6)
assert saved.to_dict()['schema'] == 'sipi.corner-impedance-design/2'
assert normalize_saved(saved.dumps()) == saved.dumps()
# result = saved.solve()
```

For this default-box microstrip the v2 box lowers Z0 by 0.65–0.80 % at the
same widths and moves the selected width from 363.125 um (v1 boxes) to
358.125 um; both changes are within the recorded 1.2 % open-wall bound of
the v1 boxes. They are a measured example, not a bound for other sections.
