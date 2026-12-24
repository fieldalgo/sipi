# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0

"""CannonballHuray warns outside the Rz range compared with measured loss; values are unchanged."""

import json
import warnings

import numpy as np
import pytest

from sipi.conductor import surface_impedance
from sipi.roughness import CANNONBALL_COMPARED_RZ_M, CannonballHuray, CausalHuray, RoughnessRangeWarning

F = np.array([1e9, 1e10, 4e10])
SIGMA = 5.8e7


def test_the_compared_range_is_the_recorded_one():
    assert CANNONBALL_COMPARED_RZ_M == (1.75e-6, 7.5e-6)
    assert issubclass(RoughnessRangeWarning, UserWarning)


@pytest.mark.parametrize('rz', [1.75e-6, 2.36e-6, 4.2e-6, 7.5e-6])
def test_no_warning_inside_or_on_the_range(rz):
    with warnings.catch_warnings():
        warnings.simplefilter('error', RoughnessRangeWarning)
        CannonballHuray(rz)


@pytest.mark.parametrize('rz,above', [(1.0e-6, False), (1.7e-6, False), (7.6e-6, True), (9.0e-6, True)])
def test_one_warning_outside_the_range(rz, above):
    with pytest.warns(RoughnessRangeWarning) as caught:
        CannonballHuray(rz)
    assert len(caught) == 1
    message = str(caught[0].message)
    assert f'rz_10point_m {rz:.4g} m is outside 1.75-7.5 um' in message
    assert ('about twice the measurement' in message) is above
    assert 'The model is unchanged' in message
    assert caught[0].filename == __file__   # points at the caller


@pytest.mark.parametrize('rz', [1.0e-6, 3e-6, 9.0e-6])
def test_values_do_not_depend_on_the_warning(rz):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RoughnessRangeWarning)
        model = CannonballHuray(rz)
    rough = surface_impedance(F, conductivity=SIGMA, roughness=model)
    equivalent = CausalHuray((0.06 * rz,), (14 * np.pi / 9,))
    np.testing.assert_array_equal(rough, surface_impedance(F, conductivity=SIGMA, roughness=equivalent))
    assert model.radius_m == 0.06 * rz and model.surface_ratio == 14 * np.pi / 9


def test_a_saved_line_warns_when_it_builds_the_model():
    from sipi.line_model import _roughness
    with pytest.warns(RoughnessRangeWarning):
        record, _, model = _roughness(json.loads('{"kind": "cannonball-huray", "rz_10point_m": 9e-06}'))
    assert isinstance(model, CannonballHuray) and record['rz_10point_m'] == 9e-6
