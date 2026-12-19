# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Strict, portable inputs for bounded single-parameter impedance design."""
from __future__ import annotations

import json

from ._validation import _json_loads
from .design import seek_impedance, _refinement
from .document import _keys, _unique_object
from .study import ImpedanceStudyDocument, _copy, _integer, _parameters, _scalar
from ._template_registry import _factory
from .impedance_material import _material_input, _models, _sample_material

__all__ = ['ImpedanceDesignDocument']

_SCHEMA = 'sipi.impedance-design/1'
_SCHEMA5 = 'sipi.impedance-design/5'
_SCHEMA6 = 'sipi.impedance-design/6'
_FIELDS = ('schema', 'template', 'parameters', 'variable', 'bounds', 'target_ohm',
           'quantity', 'tolerance_ohm', 'max_evaluations', 'mesh', 'fixed_pitch_m',
           'fixed_plane_spacing_m')


class ImpedanceDesignDocument:
    """Saved goal, positive search interval and nominally resolved mesh settings.

    Loading validates geometry but never meshes or solves. solve() uses the
    existing bounded design routine and returns its ImpedanceDesign unchanged.
    Save this input JSON separately from the result's cross-section document.
    Version 2 preserves fixed-frequency material overrides; its named variable
    is geometry-only and its target retains the real quasi-static definition.
    Version 3 binds the single search variable to a numeric material-model leaf.
    Bounds remain positive, including for parameters that otherwise allow zero
    or signed values in a study. No global or multi-variable optimum is implied.
    Version 6 (box_rule='v2') is version 5 plus box_rule "v2": every candidate
    and the nominal mesh are built with the v2 default boxes, through a
    sipi.impedance-study/5 plan. The default box_rule='v1' writes versions 1 to
    5 exactly as before.

    Units: target, tolerance and search_tolerance in ohm (saved as target_ohm,
    tolerance_ohm, search_tolerance_ohm); bounds in the units of the searched template
    parameter (m for lengths, dimensionless for eps_r); fixed_pitch_m and
    fixed_plane_spacing_m in m; frequency in Hz; mesh sizes in m.

    Arguments: quantity is the impedance study quantity the template allows ('z0' for
    one signal, 'z_diff' or 'z_diff_forward' for a symmetric pair, 'z_diff_forward'
    for an asymmetric or broadside pair); max_evaluations is the solve budget, 3 to
    10000; materials maps layer and local-region names to dielectric models evaluated
    at the fixed frequency; material_variables binds 1 to 8 alias names to numeric
    material-model leaves (as in impedance studies); refinement is the refined-mesh
    policy of seek_impedance (None or 'check', or {'policy': 'root', ...}).

    Errors: its own checks raise ValueError, for example "box_rule must be 'v1' or
    'v2'", "unsupported impedance-design schema" or "sipi.impedance-design/6 records
    box_rule 'v2'".
    GoalSeekError from the goal search, for example "target is not bracketed by the
    endpoint impedances" or "refined mesh misses target; tighten mesh settings and
    rerun".
    """
    def __init__(self, template, parameters, *, variable, bounds, target, quantity='z0',
                 tolerance=.1, max_evaluations=40, mesh=None, fixed_pitch_m=None,
                 fixed_plane_spacing_m=None, frequency=None, materials=None, material_variables=None,
                 search_tolerance=None, refinement=None, box_rule='v1'):
        if box_rule not in ('v1', 'v2'):
            raise ValueError("box_rule must be 'v1' or 'v2'")
        data = dict(schema=_SCHEMA, template=template, parameters=parameters,
            variable=variable, bounds=bounds, target_ohm=target, quantity=quantity,
            tolerance_ohm=tolerance, max_evaluations=max_evaluations,
            mesh={} if mesh is None else mesh, fixed_pitch_m=fixed_pitch_m,
            fixed_plane_spacing_m=fixed_plane_spacing_m)
        evaluation = _material_input(frequency, materials)
        if evaluation is not None:
            data.update(schema='sipi.impedance-design/2', material_evaluation=evaluation)
        if material_variables is not None:
            data.update(schema='sipi.impedance-design/3', material_evaluation=evaluation,
                        material_variables=material_variables)
        if search_tolerance is not None:
            data.update(schema='sipi.impedance-design/4', search_tolerance_ohm=search_tolerance)
        if refinement is not None:
            # Version 5: /4's fields (material and search tolerance optional) plus refinement.
            data.update(schema=_SCHEMA5, refinement=refinement)
        if box_rule == 'v2':
            # Version 6: version 5 (refinement written as 'check' when not given) plus box_rule.
            data.update(schema=_SCHEMA6, box_rule='v2')
        self._data = self._validate(data)

    @staticmethod
    def _study(data):
        evaluation = data.get('material_evaluation')
        kwargs = ({} if evaluation is None else
                  dict(frequency=evaluation['frequency_hz'], materials=_models(evaluation)))
        if 'material_variables' in data:
            kwargs['material_variables'] = data['material_variables']
        return ImpedanceStudyDocument(data['template'], data['parameters'], quantity=data['quantity'],
            sampling=dict(kind='sweep', count=2, variables=[dict(name=data['variable'],
                          lower=data['bounds'][0], upper=data['bounds'][1])]), mesh=data['mesh'],
            fixed_pitch_m=data['fixed_pitch_m'], fixed_plane_spacing_m=data['fixed_plane_spacing_m'],
            box_rule=data.get('box_rule', 'v1'), **kwargs)

    @classmethod
    def _validate(cls, data):
        data = _copy(data)
        version6 = isinstance(data, dict) and data.get('schema') == _SCHEMA6
        version5 = isinstance(data, dict) and data.get('schema') in (_SCHEMA5, _SCHEMA6)
        version4 = isinstance(data, dict) and data.get('schema') == 'sipi.impedance-design/4'
        superset = version4 or version5
        material_version = isinstance(data, dict) and (data.get('schema') in ('sipi.impedance-design/2', 'sipi.impedance-design/3')
                            or superset and ('material_evaluation' in data or 'material_variables' in data))
        version3 = isinstance(data, dict) and (data.get('schema') == 'sipi.impedance-design/3'
                    or superset and 'material_variables' in data)
        fields = (*_FIELDS, 'material_evaluation') if material_version else _FIELDS
        if version3:
            fields = (*fields, 'material_variables')
        if version4 or version5 and 'search_tolerance_ohm' in data:
            fields = (*fields, 'search_tolerance_ohm')
        if version6:
            fields = (*fields, 'box_rule')
        if version5:
            # refinement is optional on input and always written on normalization.
            _keys(data, fields, ('refinement',), where='impedance design')
        else:
            _keys(data, fields, where='impedance design')
        if data['schema'] not in (_SCHEMA, 'sipi.impedance-design/2', 'sipi.impedance-design/3',
                                  'sipi.impedance-design/4', _SCHEMA5, _SCHEMA6):
            raise ValueError('unsupported impedance-design schema')
        if version6 and data['box_rule'] != 'v2':
            raise ValueError("sipi.impedance-design/6 records box_rule 'v2'")
        if version5:
            policy, count = _refinement(data.get('refinement', {'policy': 'check'}))
            data['refinement'] = ({'policy': policy} if policy == 'check'
                                  else {'policy': policy, 'max_refined_evaluations': count})
        if material_version:
            _keys(data['material_evaluation'], ('frequency_hz', 'materials'), where='material evaluation')
            if not isinstance(data['material_evaluation']['materials'], dict):
                raise ValueError('materials must be an object')
        if not isinstance(data['bounds'], list) or len(data['bounds']) != 2:
            raise ValueError('bounds must contain two positive numbers')
        data['bounds'] = [_scalar(x, positive=True) for x in data['bounds']]
        if data['bounds'][0] >= data['bounds'][1]:
            raise ValueError('lower bound must be below upper bound')
        data['target_ohm'] = _scalar(data['target_ohm'], positive=True)
        data['tolerance_ohm'] = _scalar(data['tolerance_ohm'], positive=True)
        if 'search_tolerance_ohm' in data:
            data['search_tolerance_ohm'] = _scalar(data['search_tolerance_ohm'], positive=True)
            if data['search_tolerance_ohm'] > data['tolerance_ohm']:
                raise ValueError('search_tolerance must not exceed tolerance')
        data['max_evaluations'] = _integer(data['max_evaluations'], 3, 10000)
        if version3:
            bindings = data['material_variables']
            if not isinstance(data['variable'], str) or not isinstance(bindings, dict) or set(bindings) != {data['variable']}:
                raise ValueError('material design needs exactly one binding matching variable')
        study = cls._study(data).to_dict()
        for key in ('parameters', 'mesh', 'quantity', 'fixed_pitch_m'):
            data[key] = study[key]
        data['fixed_plane_spacing_m'] = study.get('fixed_plane_spacing_m')
        if material_version:
            data['material_evaluation'] = study['material_evaluation']
        if version3:
            data['material_variables'] = study['material_variables']
        return data

    @classmethod
    def from_dict(cls, data):
        out = cls.__new__(cls)
        out._data = cls._validate(data)
        return out

    @classmethod
    def loads(cls, text):
        def reject(value):
            raise ValueError(f'nonfinite JSON number: {value}')
        return cls.from_dict(_json_loads(text, object_pairs_hook=_unique_object, parse_constant=reject))

    def dumps(self):
        return json.dumps(self._data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)

    def to_dict(self):
        return json.loads(self.dumps())

    def solve(self):
        """Evaluate the saved bracket and verify the candidate on a refined mesh.

        GoalSeekError and its completed evaluation history propagate unchanged.
        This method performs no file IO and no dynamic code evaluation.
        """
        data = self.to_dict()
        study = self._study(data).to_dict()
        def factory(value):
            return _factory(study)(**_parameters(study, [value]))
        evaluation = data.get('material_evaluation')
        kwargs = ({} if evaluation is None else
                  dict(frequency=evaluation['frequency_hz'], materials=_models(evaluation)))
        if 'material_variables' in data:
            kwargs = dict(frequency=evaluation['frequency_hz'],
                          material_factory=lambda value: _models(_sample_material(study, [value])))
        if 'search_tolerance_ohm' in data:
            kwargs['search_tolerance'] = data['search_tolerance_ohm']
        if 'refinement' in data:
            kwargs['refinement'] = data['refinement']
        return seek_impedance(factory, data['bounds'], data['target_ohm'], quantity=data['quantity'],
            tolerance=data['tolerance_ohm'], max_evaluations=data['max_evaluations'], mesh=data['mesh'], **kwargs)
