# Editable template section inputs

[한국어](../../locales/ko/pages/packages/sipi/template_document.md) · [Cross-section JSON](design.md) · [Projects](project.md) · [Shared execution](execution.md)

`TemplateSectionDocument` preserves a supported template's name and numeric
parameters alongside its exact geometric cross-section and resolved mesh
controls. An application can restore a parameter form without guessing the
original dimensions from polygons. This is an engine input contract; a template
form or project user interface is not implemented by this class.

```python
from sipi.template_document import TemplateSectionDocument
from sipi.execution_request import SavedExecutionRequest
from sipi.execution_record import SavedExecutionRecord
from sipi.project import SavedProject

section = TemplateSectionDocument('stripline',
    dict(width=.5e-3, plane_spacing=1e-3, eps_r=4),
    mesh=dict(edge_size=40e-6, far_size=.25e-3, grade=.3))
request = SavedExecutionRequest(section.dumps())
receipt = request.run()
assert receipt['execution']['status'] == 'complete'
assert receipt['execution']['result']['z0_ohm'] > 0
# Synthetic demonstration metadata, not actual runtime provenance.
record = SavedExecutionRecord(request, receipt, run_id='demo:template-1',
    artifacts=[dict(component='sipi', version='example-only', kind='wheel', sha256='1'*64)])
project = SavedProject(request, project_id='demo:project', design_id='a',
                       title='Stripline comparison', label='Baseline')
project = project.attach_record('a', record, select=True)
restored = SavedProject.loads(project.dumps())
reopened = TemplateSectionDocument.loads(restored.prepare('a').source_text)
assert reopened.parameters == section.parameters
assert reopened.cross_section.dumps() == section.cross_section.dumps()
```

All 42 existing manufacturing template factories registered for impedance
studies are available. Existing geometric and material validity rules still
apply. Lengths use meters; relative permittivity and loss tangent are
dimensionless. This class adds no factory, solver, material model or new physical
accuracy. `analyze()` delegates to its ordinary `CrossSectionDocument` and shared
execution uses the existing cross-section result fields.

## Edit, then choose a calculation

```python
from sipi.design_document import ImpedanceDesignDocument
from sipi.study import ImpedanceStudyDocument

edited = TemplateSectionDocument(reopened.template,
    dict(reopened.parameters, width=.6e-3), mesh=reopened.mesh_options)
updated = restored.update_design('a', SavedExecutionRequest(edited.dumps()))
assert updated.current_record('a') is None
assert updated.design('a')['records'] == [record.to_dict()]

# Prepare existing goal/study inputs from the saved template without solving.
goal = ImpedanceDesignDocument(edited.template, edited.parameters,
    variable='width', bounds=[.4e-3, .8e-3], target=50,
    max_evaluations=32, mesh=edited.mesh_options)
study = ImpedanceStudyDocument(edited.template, edited.parameters,
    quantity='z0', mesh=edited.mesh_options,
    sampling=dict(kind='corners', variables=[dict(name='width', lower=.55e-3, upper=.65e-3)]))
assert goal.to_dict()['parameters'] == edited.parameters
assert study.to_dict()['parameters'] == edited.parameters
```

Edits create a new document. The example explicitly preserves mesh controls;
omitting `mesh` deliberately resolves defaults for the changed section instead.
Neither choice is a convergence certificate. Goal/study quantity, bounds,
sampling, fixed pitch and material overrides keep their own existing contracts.
Preparing those inputs does not demonstrate that a target is feasible or that
the selected mesh meets its refinement tolerance.

## Exact geometry binding

`sipi.template-section/1` has exactly `schema`, `template`, `parameters` and
`cross_section`. Parameter binding rejects unknown/missing names, booleans and
nonfinite numeric values. Default argument values are included explicitly;
`None` is permitted only for optional parameters whose existing default is
`None`. Such a default may remain `None` in the parameter list while its actual
physical geometry is fully recorded in `cross_section`.

The nested cross-section uses its existing versioned geometry schema. Its mesh
contains all four resolved controls: `edge_size`, `far_size`, `grade` and
`min_angle`. On loading, the current factory rebuilds geometry from the saved
parameters with those mesh controls. The canonical nested geometry must match
exactly. A mismatched width, material, boundary, geometry version or unresolved
mesh is rejected. A later engine that changes factory semantics must explicitly
handle migration; this class does not silently replace the stored section.

One stored difference is accepted. Before 0.0.3 a conformal coating template took
its film's side offset from the platform's `math.tan` and `math.atan2`, which can
differ by an ulp from the portable value used now
([Conformal coating](conformal_coating.md)). A conformal template document
whose stored section differs from the rebuilt one only in x coordinates of the
coating's vertices still opens, and keeps its stored values, when each such
coordinate is an offset corner of one trace and lies within 2 ulp of the size of
its terms, `max(|saved|, |rebuilt|, |x| + width/2 + delta)` for that trace. Any
other difference, a y coordinate, another region or field, or a non-conformal
template, is still rejected.

`template`, `parameters`, `cross_section`, `section` and `mesh_options` provide
detached/reconstructed values. The snapshot is immutable. `loads`/`from_dict`
reject unknown fields, duplicate keys and nonfinite JSON; preparation performs
geometry validation without field solves. The original geometric JSON formats
remain supported without inferring a template from arbitrary geometry. Shared
input byte limits and saved request/project identity remain in force.

```sh
python -m pytest -q tests/sipi/test_template_document.py tests/sipi/test_execution_request.py tests/sipi/test_execution_record.py tests/sipi/test_project.py
```

## Version 2: v2 boxes

New documents are version 2 (since 2026-11-28):
`TemplateSectionDocument(template, parameters)` equals
`TemplateSectionDocument(template, parameters, schema='sipi.template-section/2')` and
builds the section with the [v2 default boxes](design.md) and writes the
resolved `box_width`, `air_height` and `lower_air_height` (those the template
has) into `parameters`, so the saved document rebuilds the same geometry under
any later box rule. It adds `box_rule: "v2"`, and loading refuses a different
rule or a null box parameter. Existing version 1 documents load and give the
same results; pass `schema='sipi.template-section/1'` to create one. Version 1
keeps its four fields and builds v1 boxes whatever `sipi.templates.box_rule`
says; the frozen 42-case fixture is unchanged. Shared execution accepts both
versions, and a `sipi.quasistatic-line/1` document nests either one. The
workbench still creates and opens version 1 documents with v1 boxes.

```python
from sipi.template_document import TemplateSectionDocument
doc = TemplateSectionDocument('microstrip', dict(width=.3e-3, substrate_height=.2e-3, eps_r=4.))
doc.to_dict()['schema'], doc.parameters['box_width'], doc.parameters['air_height']   # 'sipi.template-section/2'; 0.016, 0.008 (80 h, 40 h)
```

The frozen 42-case fixture records the preceding factories' exact defaults,
geometry and mesh, including tapered, layered, coated and finite-ground cases.
It is an **existing-geometry regression reference**, not independent physical
truth. Two of its conformal cases were recorded again for 0.0.3, when the film
offset became portable (four coordinates each moved by one ulp); a test shifts
every `math` function the templates use by one ulp and requires the same
geometry. Separate checks compare actual direct and saved matrices, exercise an
independent Cohn stripline with mesh/outer-domain refinement, and verify project
reopening and edit invalidation. Existing numerical methods and tolerances are
unchanged. Additional UI forms, browser runtime parity and Windows acceptance
remain separate work.
