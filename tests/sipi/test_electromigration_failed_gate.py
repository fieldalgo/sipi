"""The registered electromigration gate that failed, in full (registered 2026-12-07 before the results).

E4 (c): over h = r/4, r/8, r/16 the peak ratio max|J|/J_inf must increase strictly (predicted 1.84 < 1.92 < 1.97,
approaching 2 from below by the element-constant bias -h/(3r)). Measured 1.9955, 2.0562, 2.0240: it overshoots 2 at
r/8 and then decreases (h = r/32: 2.0172, toward the finite-width value 2.008; diagnosed after the results, not a
gate). This file fails; it is kept as its own commit outside the landing. Do not change the numbers here.
"""
from test_electromigration import hole_levels  # noqa: F401  (fixture)
from sipi import electromigration_indicator


def test_e4_the_peak_ratio_increases_strictly_over_the_levels(hole_levels):  # noqa: F811
    ratios = []
    for h, result, far in hole_levels:
        out = electromigration_indicator(result, temperature=300.0, current_exponent=1.0, activation_energy=0.0,
                                         reference_current_density=far, reference_temperature=300.0)
        ratios.append(out.worst["current_density"] / far)
    assert ratios[0] < ratios[1] < ratios[2], ratios
