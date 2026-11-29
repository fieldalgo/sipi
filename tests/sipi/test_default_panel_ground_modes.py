# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Default ground modes follow box width / lowest conductor height under one bottom ground."""
from inspect import Parameter, signature

import pytest

from sipi import CrossSectionDocument
from sipi._template_registry import _TEMPLATES, _TEMPLATES_V2
from sipi.default_line import (DEFAULT_PANEL_CONTROLS, DefaultPanelTransmissionLineDocument,
                               default_panel_controls)
from sipi.execution import execute_saved
from sipi.templates import cutout_reference_microstrip

COPPER = dict(kind='surface', conductivity=58e6, ground_thickness=35e-6, relative_permeability=1.,
              roughness=dict(kind='smooth'))
# The workbench catalog's generic starting values (mm), as for the web cost table.
STARTERS = dict(width=.3, left_width=.3, right_width=.25, lower_width=.3, upper_width=.3,
                lower_top_width=.28, upper_top_width=.28, gap=.2, ground_gap=.2, ground_width=1,
                substrate_height=.2, plane_spacing=1, lower_height=.2, upper_height=.3,
                gap_lower_height=.1, trace_height=.3, offset=0, coating_height=.05,
                coating_thickness=.02, cutout_width=.6, plane_width=1)


def typical(factory):
    """Typical inputs: catalog starters, finite (35 um) conductors, automatic boxes."""
    out = {}
    for p in signature(factory).parameters.values():
        name = p.name
        if p.default is None:
            continue
        if name.endswith('eps_r'):
            out[name] = 3.5 if name.startswith('coating') else 4.
        elif name.endswith('tan_delta'):
            out[name] = 0.
        elif name.endswith('thickness') and not name.startswith('coating'):
            out[name] = 35e-6 if not p.default or p.default is Parameter.empty else p.default
        elif p.default is not Parameter.empty:
            out[name] = p.default
        else:
            out[name] = STARTERS.get(name, .1) * 1e-3
    return out


@pytest.mark.parametrize('boxes, registry', [('v1', _TEMPLATES), ('v2', _TEMPLATES_V2)])
def test_only_the_v2_cutout_changes_on_typical_inputs(boxes, registry):
    changed = {}
    for name, factory in sorted(registry.items()):
        section = factory(**typical(factory))
        boundaries = (section.bottom, section.top, section.sides)
        if boundaries not in DEFAULT_PANEL_CONTROLS:
            continue
        controls = default_panel_controls(section)
        if controls != DEFAULT_PANEL_CONTROLS[boundaries]:
            changed[name] = controls
        # The saved document writes exactly these controls.
        doc = DefaultPanelTransmissionLineDocument(CrossSectionDocument(section), [1e9], materials={},
                                                   length=.02, conductor=COPPER)
        assert doc.to_dict()['panel'] == controls
    expected = ({} if boxes == 'v1' else
                {'cutout_reference_microstrip': dict(panels_per_edge=64, ground_modes=1024,
                                                     interpolation_degree=14)})
    assert changed == expected


def cutout(lower, upper):
    return cutout_reference_microstrip(width=.3e-3, cutout_width=.6e-3, plane_width=1e-3,
        lower_height=lower, upper_height=upper, lower_eps_r=4, upper_eps_r=4, thickness=35e-6,
        plane_thickness=18e-6)


@pytest.mark.parametrize('lower, upper, modes', [
    (.2e-3, .3e-3, 1024),    # box width / plates height 200
    (.1e-3, .4e-3, 2048),    # 400
    (.05e-3, .45e-3, 4096),  # 800
    (.01e-3, .49e-3, 4096),  # 4000: capped at the solver's maximum
])
def test_rule_values(lower, upper, modes):
    assert default_panel_controls(cutout(lower, upper))['ground_modes'] == modes


def test_explicit_controls_are_kept():
    explicit = dict(panels_per_edge=64, ground_modes=512, interpolation_degree=14)
    doc = DefaultPanelTransmissionLineDocument(CrossSectionDocument(cutout(.2e-3, .3e-3)), [1e9],
                                               materials={}, length=.02, conductor=COPPER, panel=explicit)
    assert doc.to_dict()['panel'] == explicit


def test_cutout_default_line_now_completes_and_past_the_cap_it_names_volume_p1():
    ok = DefaultPanelTransmissionLineDocument(CrossSectionDocument(cutout(.2e-3, .3e-3)), [1e9],
                                              materials={}, length=.02, conductor=COPPER)
    assert execute_saved(ok.dumps())['status'] == 'complete'
    past = DefaultPanelTransmissionLineDocument(CrossSectionDocument(cutout(.01e-3, .49e-3)), [1e9],
                                                materials={}, length=.02, conductor=COPPER)
    receipt = execute_saved(past.dumps())
    assert receipt['status'] == 'failed' and receipt['error']['type'] == 'PanelCurrentError'
    assert 'already at its 4096 maximum' in receipt['error']['message']
    assert 'volume-p1' in receipt['error']['message']
