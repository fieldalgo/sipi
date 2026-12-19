# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""A strict saved contract for explicit corner-controlled impedance goals."""
from dataclasses import dataclass, field
import json

from ._validation import _json_loads
from .circuit_document import _json_copy
from .document import _keys, _number, _unique_object
from .design_document import ImpedanceDesignDocument
from .corner_study import CornerImpedanceStudyDocument
from .corner_goal import seek_corner_impedance
from .study import _parameters
from ._template_registry import _factory
from .impedance_material import _models, _sample_material

__all__ = ['CornerImpedanceDesignDocument']
_SCHEMA = 'sipi.corner-impedance-design/1'
_SCHEMA2 = 'sipi.corner-impedance-design/2'
# Nested impedance-design versions that carry a refinement policy; only version 2 nests them.
_REFINED = ('sipi.impedance-design/5', 'sipi.impedance-design/6')


def _schema_for(nested_schema):
    """Corner version for a nested design version: 2 for versions 5 and 6, otherwise 1."""
    return _SCHEMA2 if nested_schema in _REFINED else _SCHEMA


def _validated(data):
    data = _json_copy(data)
    _keys(data, ('schema', 'design', 'corner_size'), where='corner impedance design')
    if data['schema'] not in (_SCHEMA, _SCHEMA2):
        raise ValueError('unsupported corner impedance design schema')
    nested = data['design'].get('schema') if isinstance(data['design'], dict) else None
    if data['schema'] == _SCHEMA and nested in _REFINED:
        raise ValueError('corner-impedance-design/1 nests impedance-design versions 1 to 4; '
                         'version 5 and 6 refinement policies are not defined for corner goals; '
                         'save impedance-design versions 5 and 6 with the check policy as '
                         'corner-impedance-design/2')
    if data['schema'] == _SCHEMA2 and nested not in _REFINED:
        raise ValueError('corner-impedance-design/2 nests impedance-design versions 5 and 6 only; '
                         'save earlier versions as corner-impedance-design/1')
    design = ImpedanceDesignDocument.from_dict(data['design'])
    corner = _number(data['corner_size'], 'corner_size')
    canonical = design.to_dict()
    if data['schema'] == _SCHEMA2 and canonical['refinement']['policy'] != 'check':
        raise ValueError(f"corner-impedance-design/2 accepts only the 'check' refinement policy: "
                         f"a refined-mesh root along the corner snapshot (corner_size halved with the "
                         f"mesh) is not defined; save the design with refinement policy 'check', or "
                         f"solve the nested design without the corner")
    CornerImpedanceStudyDocument(design._study(canonical), corner)
    return dict(schema=data['schema'], design=canonical, corner_size=corner)


@dataclass(frozen=True, init=False)
class CornerImpedanceDesignDocument:
    """Retain the original bounded design and a separate corner target.

    Normalization performs no field solves. The direct corner goal keeps
    selected-input refinement, original budgets and typed failure history.

    Version 1 nests impedance-design versions 1 to 4. Version 2 nests versions
    5 and 6 (search_tolerance_ohm, and box_rule 'v2' for version 6) with the
    refinement policy 'check', which repeats the version-4 search and corner
    check exactly; the policy 'root' is refused because a refined-mesh root
    with the corner snapshot is not defined. The constructor writes version 2
    only for a nested version 5 or 6 design, so other inputs keep version 1
    byte for byte.

    Units: corner_size is a mesh length in m; the nested document keeps its own units.

    Errors: its own checks raise ValueError, for example "nonfinite JSON number: …";
    TypeError, for example "design must be an ImpedanceDesignDocument".
    GoalSeekError from the goal search, for example "target is not bracketed by the
    endpoint impedances".
    """
    _data_json: str = field(repr=False)

    def __init__(self, design: ImpedanceDesignDocument, corner_size):
        if not isinstance(design, ImpedanceDesignDocument):
            raise TypeError('design must be an ImpedanceDesignDocument')
        nested = design.to_dict()
        data = _validated(dict(schema=_schema_for(nested['schema']), design=nested, corner_size=corner_size))
        object.__setattr__(self, '_data_json', json.dumps(data, sort_keys=True, indent=2,
                                                       ensure_ascii=False, allow_nan=False))

    @classmethod
    def from_dict(cls, data):
        result = cls.__new__(cls)
        object.__setattr__(result, '_data_json', json.dumps(_validated(data), sort_keys=True,
                                                          indent=2, ensure_ascii=False, allow_nan=False))
        return result

    @classmethod
    def loads(cls, text):
        def reject(value): raise ValueError(f'nonfinite JSON number: {value}')
        return cls.from_dict(_json_loads(text, object_pairs_hook=_unique_object, parse_constant=reject))

    def dumps(self): return self._data_json
    def to_dict(self): return json.loads(self._data_json)
    @property
    def design(self): return ImpedanceDesignDocument.from_dict(self.to_dict()['design'])
    @property
    def corner_size(self): return self.to_dict()['corner_size']

    def solve(self):
        design = self.design; data = design.to_dict(); study = design._study(data).to_dict()
        def factory(value):
            return _factory(study)(**_parameters(study, [value]))
        evaluation = data.get('material_evaluation')
        options = ({} if evaluation is None else
                   dict(frequency=evaluation['frequency_hz'], materials=_models(evaluation)))
        if 'material_variables' in data:
            options = dict(frequency=evaluation['frequency_hz'],
                           material_factory=lambda value: _models(_sample_material(study, [value])))
        if 'search_tolerance_ohm' in data:
            options['search_tolerance'] = data['search_tolerance_ohm']
        return seek_corner_impedance(factory, data['bounds'], data['target_ohm'],
            corner_size=self.corner_size, quantity=data['quantity'], tolerance=data['tolerance_ohm'],
            max_evaluations=data['max_evaluations'], mesh=data['mesh'], **options)
