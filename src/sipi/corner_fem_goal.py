# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Bounded line quantity goals with explicit corner-controlled FEM currents."""
from dataclasses import dataclass
from .corner_fem_line import CornerFEMShapeTransmissionLineDocument
from .line_goal import _seek_line_quantity
from .fem_shape_goal import (FEMShapeLineQuantityDesign, FEMShapeLineQuantityGoalError,
                             _decorate, _checked_refinement, _refine)

__all__ = ['CornerFEMShapeLineQuantityDesign', 'seek_corner_fem_shape_line_quantity']


def _refine_corner(data):
    data['line'] = _refine(data['line'])
    data['corner_size'] /= 2
    return data


@dataclass(frozen=True)
class CornerFEMShapeLineQuantityDesign(FEMShapeLineQuantityDesign):
    """A FEM-shape line quantity goal met with a fixed corner mesh target, on the requested
    and on the refined mesh.

    value, target and tolerance are in ohms for the impedance quantities
    (impedance_real, differential_forward_impedance_real, common_forward_impedance_real)
    and in Np/m for attenuation; parameter has the units of the factory's argument.
    result and refined_result are the two solved lines; history keeps every evaluation.

    Fields: refined_value is the quantity on the refined mesh.

    Example: docs/packages/sipi/corner_fem_goal.md runs
    seek_corner_fem_shape_line_quantity, which returns it; that block is marked slow and
    runs in the daily full validation, not on each pull request.
    """
    @property
    def document(self):
        return CornerFEMShapeTransmissionLineDocument.loads(self.result.input_json)

    @property
    def refined_document(self):
        return CornerFEMShapeTransmissionLineDocument.loads(self.refined_result.input_json)

    def to_dict(self):
        out = super().to_dict()
        out['scope'] = 'bounded-single-parameter-corner-fem-shape-line-goal'
        return out


def seek_corner_fem_shape_line_quantity(factory, bounds, target, *, quantity, tolerance,
                                        max_evaluations=40):
    """Seek a scalar or launched paired quantity with explicit corner inputs.

    The factory returns a CornerFEMShapeTransmissionLineDocument with one
    positive frequency and zero length. The existing identity, attempt budget,
    bracket and bisection rules apply. Refinement halves resolved edge/far/grade
    and corner settings on the frozen selected input, without recalling the
    factory. Both absolute target checks and the original 0.005 relative
    quantity-change check remain mandatory. Current derivative, flux and metal
    gates are unchanged; typed failures retain complete corner input/history.

    This bounded search does not certify weak mutual loss, outer boundaries,
    continuity, uniqueness or global accuracy. Saved factories are a separate
    contract; this function does not serialize a callable.

    Arguments: factory(parameter) returns the CornerFEMShapeTransmissionLineDocument;
    bounds holds the positive (lower, upper) search interval in the factory's units;
    quantity is impedance_real, attenuation, differential_forward_impedance_real or
    common_forward_impedance_real; target and the absolute tolerance are in ohm, or
    Np/m for attenuation; max_evaluations is the attempt budget, 3 to 10000.

    Returns: a CornerFEMShapeLineQuantityDesign.

    Errors: the functions it calls raise TypeError, "factory must be callable";
    ValueError, for example "bounds must contain two positive finite numbers", "lower
    parameter bound must be below upper" or an unknown quantity.
    """
    result = _seek_line_quantity(factory, bounds, target, quantity=quantity,
        tolerance=tolerance, max_evaluations=max_evaluations,
        document_type=CornerFEMShapeTransmissionLineDocument,
        design_type=CornerFEMShapeLineQuantityDesign,
        error_type=FEMShapeLineQuantityGoalError, refine_input=_refine_corner,
        decorate_error=_decorate, input_metadata=lambda data: data['line'])
    return _checked_refinement(result, quantity)
