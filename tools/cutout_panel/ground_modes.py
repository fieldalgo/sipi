# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Why the default panel line fails on cutout_reference_microstrip: a ground-mode study.

For a few cutout geometries (and layered_microstrip in the same box for
comparison) this computes the vacuum panel current factors with
ground_modes 512, 1024, 2048 and 4096 at the default panels_per_edge 64 and
interpolation_degree 14. It records the solver's ground Fourier refinement
error (modes M against 2M, accepted at <= 1e-10; for a refused run, the value
that was refused), the time, and C0 and the current Gram matrices relative to
the 4096-mode result. A study script: it changes no engine code.

    PYTHONPATH=src:<galerkin>/src:<meshine>/src python tools/cutout_panel/ground_modes.py
"""
import json
import sys
import time

import numpy as np

import galerkin.laplace_boundary as boundary
from sipi.panel_conductor import panel_surface_current_factors
from sipi.templates import cutout_reference_microstrip, layered_microstrip

COMMON = dict(width=.3e-3, lower_height=.2e-3, upper_height=.3e-3, lower_eps_r=4, upper_eps_r=4,
              thickness=35e-6)
CASES = {
    'cutout 0.6 / plane 1.0 mm': lambda: cutout_reference_microstrip(cutout_width=.6e-3, plane_width=1e-3,
                                                                     plane_thickness=35e-6, **COMMON),
    'cutout 0.1 / plane 0.2 mm': lambda: cutout_reference_microstrip(cutout_width=.1e-3, plane_width=.2e-3,
                                                                     plane_thickness=35e-6, **COMMON),
    'cutout 1.0 / plane 2.0 mm': lambda: cutout_reference_microstrip(cutout_width=1e-3, plane_width=2e-3,
                                                                     plane_thickness=35e-6, **COMMON),
    # A thin lower dielectric (0.1 under 0.4 mm) and a wide cutout raise box width / strip height.
    'thin lower 0.1 / upper 0.4 mm': lambda: cutout_reference_microstrip(
        cutout_width=.6e-3, plane_width=1e-3, plane_thickness=35e-6,
        **dict(COMMON, lower_height=.1e-3, upper_height=.4e-3)),
    'cutout 10 / plane 5 mm': lambda: cutout_reference_microstrip(cutout_width=10e-3, plane_width=5e-3,
                                                                  plane_thickness=35e-6, **COMMON),
}
MODES = (512, 1024, 2048, 4096)


def recorded_relative():
    """Record every relative error the boundary solver computes (the ground one is last)."""
    values = []
    original = boundary._relative

    def relative(a, b):
        value = original(a, b)
        values.append(float(value))
        return value
    boundary._relative = relative
    return values


def run(section, modes, values):
    values.clear()
    start = time.perf_counter()
    try:
        factors = panel_surface_current_factors(section, panels_per_edge=64, ground_modes=modes,
                                                interpolation_degree=14)
        return dict(status='ok', seconds=round(time.perf_counter() - start, 2),
                    ground_error=factors.diagnostics['ground_refinement_error'],
                    C0=np.asarray(factors.C0), parts=np.asarray(factors.parts))
    except ValueError as exc:
        return dict(status='refused', seconds=round(time.perf_counter() - start, 2),
                    ground_error=values[-1] if values else None, error=str(exc))


def main():
    values = recorded_relative()
    out = []
    for name, build in CASES.items():
        cutout = build()
        # The same box without the inner-plane strips.
        plain = layered_microstrip(box_width=cutout.width, air_height=cutout.layers[-1].thickness, **COMMON)
        for label, section in ((name, cutout), (name + ', layered_microstrip same box', plain)):
            lowest = min(t.y for t in section.traces)
            rows = {m: run(section, m, values) for m in MODES}
            ref = rows[MODES[-1]]
            for m in MODES:
                row = rows[m]
                record = dict(case=label, modes=m, status=row['status'], seconds=row['seconds'],
                              ground_error=row['ground_error'], box_width_m=section.width,
                              lowest_conductor_m=lowest, width_over_height=section.width / lowest)
                if row['status'] == 'ok' and ref['status'] == 'ok':
                    record['C0_rel_change_vs_4096'] = float(np.max(abs(row['C0'] - ref['C0'])) / np.max(abs(ref['C0'])))
                    record['gram_rel_change_vs_4096'] = float(np.max(abs(row['parts'] - ref['parts'])) / np.max(abs(ref['parts'])))
                if row.get('error'):
                    record['error'] = row['error']
                print(json.dumps(record), flush=True)
                out.append(record)
    json.dump(out, sys.stdout if len(sys.argv) < 2 else open(sys.argv[1], 'w'), indent=1)


if __name__ == '__main__':
    main()
