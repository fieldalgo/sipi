# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Bounded single-parameter impedance design with a separate mesh check."""

from __future__ import annotations

from dataclasses import dataclass
from contextlib import contextmanager
import math
import json
from numbers import Real
import numpy as np
from meshine import MeshSizeLimitError

from ._mesh_input import INHERIT, check_max_points, point_limit
from ._mesh_progress import mesh_evaluation
from .crosssection import CrossSection
from .document import CrossSectionDocument
from .corner_document import CornerCrossSectionDocument
from .impedance_material import (_material_input, _analyze_material, _frequency,
                                 _MaterialMeshReuse)
from .quasistatic import LineParameters

__all__ = ['ImpedanceDesign', 'DesignEvaluation', 'GoalSeekError',
           'GoalMeshSizeLimitError', 'seek_impedance']


@dataclass(frozen=True)
class DesignEvaluation:
    """One solve of an impedance search: parameter in the units of the caller's factory,
    impedance in ohms and stage 'search' or 'refinement'.

    Example: docs/packages/sipi/design.md runs seek_impedance; the history of its
    result holds these rows.
    """
    parameter: float
    impedance: float
    stage: str


@dataclass(frozen=True)
class ImpedanceDesign:
    """Successful target on both requested and refined meshes.

    impedances and residuals are in ohms; parameter has the units of the
    caller's factory. document is the requested-mesh input, not the refined
    one. This is a numerical check, not a certified manufacturing tolerance.
    material_evaluation_json, when present, stores the fixed frequency/models
    and must accompany document to reproduce the impedance.

    Fields: refined_impedance [ohm] is the impedance on the refined mesh; quantity is
    'z0', 'z_diff' or 'z_diff_forward'; history lists every DesignEvaluation; basis is
    'refined' and search_parameter the search-mesh root only when the 'root'
    refinement policy corrected the parameter (None otherwise).

    Example: docs/packages/sipi/design.md runs seek_impedance, which returns it.
    """
    parameter: float
    target: float
    impedance: float
    refined_impedance: float
    quantity: str
    document: CrossSectionDocument | CornerCrossSectionDocument
    history: tuple[DesignEvaluation, ...]
    material_evaluation_json: str | None = None
    # Set only by refinement policy 'root': the answer is the refined-mesh root
    # (basis 'refined'); search_parameter is the search-mesh root it started from.
    basis: str | None = None
    search_parameter: float | None = None

    @property
    def residual(self):
        return self.impedance-self.target

    @property
    def refined_residual(self):
        return self.refined_impedance-self.target

    @property
    def mesh_change(self):
        return self.refined_impedance-self.impedance


class GoalSeekError(RuntimeError):
    """A bounded search failed; history contains completed evaluations only.

    Arguments: message is the error text; history holds the completed DesignEvaluation
    rows.

    Example: docs/packages/sipi/design.md runs seek_impedance, which raises it when a
    step fails.
    """
    def __init__(self, message, history):
        super().__init__(message)
        self.history = tuple(history)


class GoalMeshSizeLimitError(GoalSeekError, MeshSizeLimitError):
    """A field mesh exceeded its point budget, retaining completed goal work.

    Catchable as either original exception family. parameter has the factory's
    units; stage is search or refinement. input_json contains the failed
    geometry with resolved mesh settings, without attempting another solve.

    Arguments: message is the error text; history holds the completed DesignEvaluation
    rows (attempts is its length plus one); cause_type names the original exception
    type; material_evaluation_json is the fixed frequency/model snapshot of the failed
    point, when one was used.

    Example: docs/packages/sipi/design.md runs seek_impedance, which raises it when a
    step fails.
    """
    def __init__(self, message, history, *, parameter, stage, cause_type,
                 input_json, material_evaluation_json=None):
        super().__init__(message, history)
        self.parameter = parameter
        self.stage = stage
        self.attempts = len(self.history) + 1
        self.cause_type = cause_type
        self.input_json = input_json
        self.material_evaluation_json = material_evaluation_json


REFINEMENT_POLICIES = ('check', 'root')
DEFAULT_MAX_REFINED_EVALUATIONS = 3


def _refinement(value):
    """(policy, max_refined_evaluations) of a refinement argument.

    None or 'check': the original refined-mesh check. A dict
    {'policy': 'check'} is the same; {'policy': 'root', 'max_refined_evaluations': n}
    (n an integer 1-8, default 3) corrects the width on the refined mesh when the
    check misses.
    """
    if value is None or value == 'check':
        return 'check', None
    if not isinstance(value, dict) or value.get('policy') not in REFINEMENT_POLICIES:
        raise ValueError("refinement must be None, 'check' or {'policy': 'check' | 'root', ...}")
    if value['policy'] == 'check':
        if set(value) != {'policy'}:
            raise ValueError("refinement policy 'check' takes no other fields")
        return 'check', None
    if not set(value) <= {'policy', 'max_refined_evaluations'}:
        raise ValueError("refinement policy 'root' takes only max_refined_evaluations")
    count = value.get('max_refined_evaluations', DEFAULT_MAX_REFINED_EVALUATIONS)
    if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 8:
        raise ValueError('max_refined_evaluations must be an integer from 1 to 8')
    return 'root', count


def _positive(name, value):
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value) or value <= 0:
        raise ValueError(f'{name} must be a positive finite real number')
    return float(value)


def seek_impedance(factory, bounds, target, *, quantity='z0', tolerance=0.1,
                   mesh=None, max_evaluations=40, frequency=None, materials=None,
                   material_factory=None, return_line=False, search_tolerance=None,
                   refinement=None, max_points=INHERIT):
    """Bisect a positive parameter range, then check a refined mesh.

    factory(parameter) returns a CrossSection. quantity is z0 (one signal),
    z_diff (a symmetric pair), or z_diff_forward (a pair's real lossless
    forward-current launch, Icommon=0). bounds have the factory parameter's units;
    target/tolerance are ohms. Factory errors propagate unchanged.
    A field MeshSizeLimitError becomes GoalMeshSizeLimitError with its original
    cause, completed history and failed input; other solver errors propagate.

    Both endpoints must be valid. Apart from an endpoint already within
    tolerance, their residuals must bracket zero. Reserve one solve for a final
    refinement (edge_size, far_size and grade halved). Both the requested and
    refined impedances must be within tolerance of target, or GoalSeekError is
    raised. Tighten mesh options and rerun if refinement misses the target.
    No function promises monotonicity for an arbitrary factory.

    search_tolerance optionally sets a tighter requested-mesh stopping residual
    in ohms. It must be positive, finite and no greater than tolerance. None
    preserves the original search. Both endpoint selection and bisection use
    this threshold; the separate refined result still uses tolerance. This
    can leave room for discretization drift, but never guarantees convergence
    or increases the evaluation/mesh budget. ImpedanceDesignDocument version 4
    can preserve this option for saved execution.

    Supply frequency (Hz) and materials together to evaluate fixed scalar or
    principal-axis models. Impedance still uses Re(C_complex) and vacuum L,
    not conductor R or a complex lossy characteristic impedance. The result's
    material_evaluation_json must accompany its geometry document for replay.
    Alternatively, material_factory(parameter) returns the model mapping at
    each search point. Supply a fixed frequency and omit materials. The chosen
    mapping is captured once and reused unchanged for the refinement solve.

    With return_line=True, return (ImpedanceDesign, LineParameters). The line
    contains independent read-only matrix snapshots from the selected requested
    mesh and material evaluation, not the refined mesh. No additional field
    solve occurs. The default False preserves the original result type/fields.
    Both modes require the same successful refinement; failures return no line.

    refinement selects what happens when the refined check misses. None or
    'check' (the default) raises GoalSeekError as before. {'policy': 'root',
    'max_refined_evaluations': n} (n 1-8, default 3) instead corrects the
    parameter on the refined mesh by secant steps, starting from the slope of
    the two search points nearest the search root, within the original bounds
    and the evaluation budget, until the refined impedance is within
    tolerance. Each refined step is recorded with stage 'root'; one
    requested-mesh solve at the corrected parameter follows (stage
    'root-search'), so the result keeps both impedances. The result then has
    basis 'refined' and search_parameter (the search-mesh root): its
    refined_impedance meets the tolerance, its impedance (requested mesh) need
    not. Refusals name the reason (no usable slope, bounds, budget, or the
    refined mesh past the point limit, which cannot be corrected).

    Within one material search, identical geometry documents and mesh controls
    reuse their mesh and vacuum capacitance. Material validation and evaluation
    still run at every point. Any document change replaces the one retained
    mesh; refinement builds its own mesh. History and max_evaluations count
    evaluated search/refinement points, not mesh builds or factorizations.

    max_points sets the point limit of every mesh of the search and of the
    refined check: an integer >= 1, or None for no limit. Without it meshine's
    300,000 points apply (see CrossSection.mesh). A mesh that fits is the same
    under any limit.

    Returns: an ImpedanceDesign, or with return_line=True the pair (ImpedanceDesign,
    LineParameters).

    Errors: the functions it calls raise TypeError, for example "factory must be
    callable" or "max_points must be an integer >= 1 or None"; ValueError, for example
    "bounds must contain two positive finite numbers" or "lower bound must be smaller
    than upper bound".
    """
    max_points = check_max_points(max_points)
    with point_limit(max_points):
        return _seek_impedance(factory, bounds, target, quantity=quantity, tolerance=tolerance,
            mesh=mesh, max_evaluations=max_evaluations, frequency=frequency, materials=materials,
            material_factory=material_factory, return_line=return_line, search_tolerance=search_tolerance,
            refinement=refinement)


def _seek_impedance(factory, bounds, target, *, quantity='z0', tolerance=0.1,
                    mesh=None, max_evaluations=40, frequency=None, materials=None,
                    material_factory=None, return_line=False, search_tolerance=None,
                    document_factory=None, refinement_keys=('edge_size', 'far_size', 'grade'),
                    refinement=None):
    """Share the bounded search while keeping snapshot/refinement policies explicit."""
    if document_factory is None:
        document_factory = CrossSectionDocument
    if type(return_line) is not bool:
        raise ValueError('return_line must be a boolean')
    if not callable(factory):
        raise TypeError('factory must be callable')
    if quantity not in ('z0', 'z_diff', 'z_diff_forward'):
        raise ValueError('quantity must be z0, z_diff or z_diff_forward')
    try:
        lower, upper = bounds
    except (TypeError, ValueError) as exc:
        raise ValueError('bounds must contain two positive finite numbers') from exc
    lower, upper = _positive('lower bound', lower), _positive('upper bound', upper)
    if lower >= upper:
        raise ValueError('lower bound must be smaller than upper bound')
    target, tolerance = _positive('target', target), _positive('tolerance', tolerance)
    search_tolerance = (tolerance if search_tolerance is None
                        else _positive('search_tolerance', search_tolerance))
    if search_tolerance > tolerance:
        raise ValueError('search_tolerance must not exceed tolerance')
    if isinstance(max_evaluations, bool) or not isinstance(max_evaluations, int) or max_evaluations < 3:
        raise ValueError('max_evaluations must be an integer >= 3')
    policy, max_refined = _refinement(refinement)
    options = {} if mesh is None else dict(mesh)
    if material_factory is not None:
        if not callable(material_factory) or materials is not None or frequency is None:
            raise ValueError('material_factory requires fixed frequency, is callable, and excludes materials')
        frequency = _frequency(frequency)
        material = None
    else:
        material = _material_input(frequency, materials)
    history = []
    material_mesh = _MaterialMeshReuse()

    @contextmanager
    def preserve_mesh_failure(parameter, stage, document, evaluated_material):
        try:
            with mesh_evaluation(stage, parameter):
                yield
        except MeshSizeLimitError as exc:
            section = document.section
            failed = document_factory(section,
                mesh=section.mesh_settings(**document.mesh_options))
            material_json = (None if evaluated_material is None else
                             json.dumps(evaluated_material, sort_keys=True, allow_nan=False))
            advice = ('; refined-mesh root correction needs the refined mesh: coarsen the '
                      'search mesh (edge_size first)'
                      if policy == 'root' and stage in ('refinement', 'root') else '')
            raise GoalMeshSizeLimitError(
                f'mesh point limit during {stage}: {exc}{advice}', history,
                parameter=parameter, stage=stage, cause_type=type(exc).__name__,
                input_json=failed.dumps(), material_evaluation_json=material_json) from exc

    def evaluate(parameter):
        if len(history) >= max_evaluations-1:
            raise GoalSeekError('evaluation limit reached before target convergence', history)
        section = factory(parameter)
        doc = document_factory(section, mesh=options)
        evaluated_material = (material if material_factory is None else
                              _material_input(frequency, material_factory(parameter)))
        with preserve_mesh_failure(parameter, 'search', doc, evaluated_material):
            line = (doc.analyze() if evaluated_material is None
                    else _analyze_material(doc, evaluated_material, quantity,
                                           mesh_reuse=material_mesh))
        value = impedance(line)
        history.append(DesignEvaluation(parameter, value, 'search'))
        # Snapshot before another factory/solver call can reuse mutable arrays.
        # Only small per-unit-length matrices are retained, never field vectors.
        selected_line = None
        if return_line:
            matrices = {}
            for name in ('C', 'C0', 'L', 'C_loss'):
                array = np.array(getattr(line, name), copy=True)
                array.setflags(write=False)
                matrices[name] = array
            selected_line = LineParameters(tuple(line.names), **matrices)
        return value-target, doc, evaluated_material, selected_line

    def impedance(line):
        value = line.even_odd()['z_diff'] if quantity == 'z_diff' else getattr(line, quantity)
        if not math.isfinite(value) or value <= 0:
            raise GoalSeekError('solver returned invalid impedance', history)
        return float(value)

    bounds_given = (lower, upper)

    def refined_root(search_x, refined, search_doc):
        """Policy 'root': secant steps on the refined mesh after a missed check."""
        def refined_mesh(section):
            searched = document_factory(section, mesh=options)
            fine = section.mesh_settings(**searched.mesh_options)
            for key in refinement_keys:
                fine[key] /= 2
            return fine

        # Initial slope from the two search points nearest the search root.
        searched = {}
        for row in history:
            if row.stage == 'search':
                searched[row.parameter] = row.impedance
        near = sorted(searched, key=lambda p: (abs(p - search_x), p))[:2]
        slope = ((searched[near[1]] - searched[near[0]]) / (near[1] - near[0])
                 if len(near) == 2 and near[1] != near[0] else float('nan'))
        if not math.isfinite(slope) or slope == 0:
            raise GoalSeekError('refined-mesh root correction has no usable slope from the search', history)
        x, z = search_x, refined
        for _ in range(max_refined):
            step = x - (z - target) / slope
            if not bounds_given[0] <= step <= bounds_given[1]:
                raise GoalSeekError('refined-mesh root correction left the search bounds', history)
            # One evaluation for this refined step and one for the final requested-mesh solve.
            if len(history) + 2 > max_evaluations:
                raise GoalSeekError('evaluation limit reached during refined-mesh root correction', history)
            section = factory(step)
            evaluated = (material if material_factory is None else
                         _material_input(frequency, material_factory(step)))
            fine = refined_mesh(section)
            fine_doc = document_factory(section, mesh=fine)
            with preserve_mesh_failure(step, 'root', fine_doc, evaluated):
                line = (section.analyze(**fine) if evaluated is None
                        else _analyze_material(fine_doc, evaluated, quantity, mesh_reuse=material_mesh))
            value = impedance(line)
            history.append(DesignEvaluation(step, value, 'root'))
            if step != x and value != z:
                slope = (value - z) / (step - x)
            x, z = step, value
            if abs(z - target) <= tolerance:
                break
        else:
            raise GoalSeekError(f'refined-mesh root correction did not reach the target within '
                                f'{max_refined} refined evaluations', history)
        # The requested-mesh impedance at the corrected parameter, for the record.
        section = factory(x)
        final_doc = document_factory(section, mesh=options)
        evaluated = (material if material_factory is None else
                     _material_input(frequency, material_factory(x)))
        with preserve_mesh_failure(x, 'root-search', final_doc, evaluated):
            line = (final_doc.analyze() if evaluated is None
                    else _analyze_material(final_doc, evaluated, quantity, mesh_reuse=material_mesh))
        value = impedance(line)
        history.append(DesignEvaluation(x, value, 'root-search'))
        selected_line = None
        if return_line:
            matrices = {}
            for name in ('C', 'C0', 'L', 'C_loss'):
                array = np.array(getattr(line, name), copy=True)
                array.setflags(write=False)
                matrices[name] = array
            selected_line = LineParameters(tuple(line.names), **matrices)
        saved = (None if evaluated is None else
                 json.dumps(evaluated, sort_keys=True, allow_nan=False))
        result = ImpedanceDesign(x, target, value, z, quantity, final_doc, tuple(history), saved,
                                 basis='refined', search_parameter=search_x)
        return (result, selected_line) if return_line else result

    fl, dl, ml, ll = evaluate(lower)
    fu, du, mu, lu = evaluate(upper)
    if abs(fl) <= search_tolerance or abs(fu) <= search_tolerance:
        x, residual, doc, selected_material, selected_line = (
            (lower, fl, dl, ml, ll) if abs(fl) <= abs(fu)
            else (upper, fu, du, mu, lu))
    else:
        if (fl > 0) == (fu > 0):
            raise GoalSeekError('target is not bracketed by the endpoint impedances', history)
        while True:
            x = lower+(upper-lower)/2
            if x == lower or x == upper:
                raise GoalSeekError('parameter resolution exhausted before target convergence', history)
            residual, doc, selected_material, selected_line = evaluate(x)
            if abs(residual) <= search_tolerance:
                break
            if (residual > 0) == (fl > 0):
                lower, fl = x, residual
            else:
                upper = x

    section = doc.section
    fine = section.mesh_settings(**doc.mesh_options)
    for key in refinement_keys:
        fine[key] /= 2
    refined_doc = document_factory(section, mesh=fine)
    with preserve_mesh_failure(x, 'refinement', refined_doc, selected_material):
        refined_line = (section.analyze(**fine) if selected_material is None
                        else _analyze_material(refined_doc, selected_material, quantity,
                                               mesh_reuse=material_mesh))
    refined = impedance(refined_line)
    history.append(DesignEvaluation(x, refined, 'refinement'))
    if abs(refined-target) > tolerance:
        if policy != 'root':
            raise GoalSeekError('refined mesh misses target; tighten mesh settings and rerun', history)
        return refined_root(x, refined, doc)
    saved = (None if selected_material is None else
             json.dumps(selected_material, sort_keys=True, allow_nan=False))
    result = ImpedanceDesign(x, target, residual+target, refined, quantity, doc, tuple(history), saved)
    return (result, selected_line) if return_line else result

