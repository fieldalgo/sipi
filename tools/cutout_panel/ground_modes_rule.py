# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Ground-mode margin of the default panel line on every registered template.

For each template, typical inputs (the workbench catalog's generic starting
values, with 35 um wherever a conductor thickness starts at 0, since surface
loss needs finite conductors; plane_thickness included) and the default box,
this records the boundary combination the transmission-line/8 default picks,
w/d = box width / height of the lowest conductor bottom above the bottom
ground, and, for the bottom-ground panel path (the only one that uses
ground_modes), the ground refinement error at 512 modes (accepted at <= 1e-10)
and the smallest of 512/1024/2048/4096 that passes. It also applies the
candidate rule max(512, next power of two >= 6 w/d), at most 4096, and says
whether it changes the resolved ground_modes. A study script: no engine change.

    PYTHONPATH=src:<galerkin>/src:<meshine>/src python tools/cutout_panel/ground_modes_rule.py OUT.json [v2|v1]
"""
import json
import math
import sys
import time

import galerkin.laplace_boundary as boundary
from sipi._template_registry import _TEMPLATES, _TEMPLATES_V2
from sipi.panel_conductor import panel_surface_current_factors

STARTERS = dict(width=.3, left_width=.3, right_width=.25, lower_width=.3, upper_width=.3,
                lower_top_width=.28, upper_top_width=.28, gap=.2, ground_gap=.2, ground_width=1,
                substrate_height=.2, plane_spacing=1, lower_height=.2, upper_height=.3,
                gap_lower_height=.1, trace_height=.3, thickness=.035, left_thickness=.035,
                right_thickness=.035, lower_thickness=.035, upper_thickness=.035,
                coating_height=.05, coating_thickness=.02, offset=0)


# v2 template boxes, as new template-section/2 documents resolve them (the
# registry itself stays v1); 'v1' for the saved /1 documents and workbench forms.
BOXES = 'v2'
# Proposed catalog starting values where the generic ones build no section.
CATALOG_OVERRIDES = {'cutout_reference_microstrip': dict(cutout_width=.6e-3, plane_width=1e-3,
                                                         plane_thickness=18e-6)}


def starting_values(factory):
    """The catalog view's generic starting values in SI (workbench/ui/catalog.js), finite conductors."""
    from inspect import Parameter, signature
    out = {}
    for p in signature(factory).parameters.values():
        if p.default is not Parameter.empty and p.default is None:
            continue  # automatic
        name = p.name
        length = not (name.endswith('eps_r') or name.endswith('tan_delta'))
        if p.default is not Parameter.empty and not isinstance(p.default, bool):
            value = p.default
        elif name in STARTERS:
            value = STARTERS[name] * 1e-3
        elif name.endswith('eps_r'):
            value = 3.5 if name.startswith('coating') else 4
        elif name.endswith('tan_delta'):
            value = 0
        else:
            value = .1e-3 if length else 1
        if name.endswith('thickness') and not name.startswith('coating') and value == 0:
            value = 35e-6
        out[name] = value
    return out


def rule(ratio):
    return min(4096, max(512, 2 ** math.ceil(math.log2(6 * ratio))))


def ground_error(section, modes, values):
    values.clear()
    start = time.perf_counter()
    try:
        factors = panel_surface_current_factors(section, panels_per_edge=64, ground_modes=modes,
                                                interpolation_degree=14)
        return factors.diagnostics['ground_refinement_error'], None, time.perf_counter() - start
    except ValueError as exc:
        # The refused ground check is the last relative error the solver computed.
        last = values[-1] if values and 'ground Fourier' in str(exc) else None
        return last, str(exc), time.perf_counter() - start


def main(out_path, boxes='v2'):
    global BOXES
    BOXES = boxes
    values = []
    original = boundary._relative

    def relative(a, b):
        value = original(a, b)
        values.append(float(value))
        return value
    boundary._relative = relative
    records = []
    registry = _TEMPLATES_V2 if BOXES == 'v2' else _TEMPLATES
    for name, factory in sorted(registry.items()):
        record = dict(template=name, boxes=BOXES)
        try:
            inputs = starting_values(factory)
            inputs.update(CATALOG_OVERRIDES.get(name, {}))
            section = factory(**inputs)
        except Exception as exc:
            record.update(status='inputs refused', error=str(exc)[:160])
            records.append(record)
            print(json.dumps(record), flush=True)
            continue
        combo = (section.bottom, section.top, section.sides)
        lowest = min(t.y for t in section.traces)
        ratio = section.width / lowest if lowest > 0 else None
        record.update(boundaries=list(combo), box_width_m=section.width, lowest_conductor_m=lowest,
                      width_over_height=ratio)
        if ratio is not None and combo in (('ground', 'open', 'open'), ('ground', 'ground', 'open')):
            record['rule_modes'] = rule(ratio)
            record['rule_changes_saved_value'] = record['rule_modes'] != 512
        if combo == ('ground', 'open', 'open'):
            error, refusal, seconds = ground_error(section, 512, values)
            record.update(error_512=error, seconds_512=round(seconds, 2), passes_512=refusal is None)
            if refusal and 'ground Fourier' not in refusal:
                record['refusal_512'] = refusal
            elif refusal:
                for modes in (1024, 2048, 4096):
                    error, again, seconds = ground_error(section, modes, values)
                    if again is None:
                        record.update(needed_modes=modes, error_needed=error, seconds_needed=round(seconds, 2))
                        break
                    if 'ground Fourier' not in again:
                        record['refusal_%d' % modes] = again
                        break
        elif combo == ('ground', 'ground', 'open'):
            record['note'] = 'two-ground panel: ground_modes is range-checked but not used'
        records.append(record)
        print(json.dumps(record), flush=True)
    with open(out_path, 'w', encoding='utf-8') as handle:
        json.dump(dict(schema='sipi.panel-ground-modes-rule/1', records=records), handle, indent=1)
        handle.write('\n')


if __name__ == '__main__':
    main(sys.argv[1], *sys.argv[2:3])
