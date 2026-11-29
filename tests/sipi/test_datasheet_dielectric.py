# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Causal broadband models from datasheet Dk/Df points, checked independently.

Causality is checked two ways that do not use the model's formula: a numerical
Kramers-Kronig integral of the loss, and the arrival of a lossy line's impulse response
before t = 0 (the precursor measure of the time-domain eye study).
"""
import json
import math

import numpy as np
import pytest

from sipi import microstrip
from sipi.datasheet_dielectric import causal_replacement, fit_datasheet_dielectric
from sipi.dielectric import (ConstantDielectric, DebyeDielectric, WidebandDielectric,
                             dielectric_from_dict, dielectric_to_dict, dispersive_line)

C0 = 299792458.


def kramers_kronig_real(model, frequency, eps_inf):
    """eps'(f) from eps''(f') alone: eps_inf + (2/pi) int [f' e''(f') - f e''(f)]/(f'^2 - f^2) df'.

    The subtracted term integrates to zero over (0, inf) and removes the principal-value
    singularity. Integrated in ln f' from 1e-2 Hz to 1e16 Hz on 200,001 points.
    """
    u = np.linspace(math.log(1e-2), math.log(1e16), 200001)
    x = np.exp(u)
    loss = -model.permittivity(x).imag
    result = []
    for f in frequency:
        at = -model.permittivity(np.array([f])).imag[0]
        with np.errstate(invalid='ignore', divide='ignore'):
            g = (x*loss - f*at)/(x*x - f*f)*x
        bad = ~np.isfinite(g)
        g[bad] = .5*(g[np.flatnonzero(bad) - 1] + g[np.flatnonzero(bad) + 1])
        result.append(eps_inf + 2/np.pi*np.trapezoid(g, u))
    return np.array(result)


def precursor_area(model, *, length=.3, window=100e-9, step=2.5e-12, rise=20e-12, before=20e-9):
    """|sum h(t<0)|/|sum h| of exp(-j 2 pi f l sqrt(eps)/c0) with a Gaussian 20-80 % rise.

    A homogeneous TEM line of length ``length``; the last ``before`` of the periodic window
    is t < 0. The definition is that of the time-domain eye engine's causality report.
    """
    n = int(round(window/step))
    f = np.fft.rfftfreq(n, step)
    transfer = np.exp(-2j*np.pi*f*length*np.sqrt(model.permittivity(f))/C0)
    sigma = rise/(2*0.8416212335729143)
    h = np.fft.irfft(transfer*np.exp(-2*(np.pi*f*sigma)**2), n)
    return abs(h[-int(round(before/step)):].sum())/abs(h.sum())


def test_points_from_a_causal_wideband_material_are_reproduced_and_the_band_follows():
    reference = WidebandDielectric(4., .02, 1e9)
    for points in ([1e9], [1e9, 1e10], [1e8, 1e9, 1e10]):
        eps = reference.permittivity(np.array(points))
        fit = fit_datasheet_dielectric(points, eps.real, -eps.imag/eps.real)
        # One or two points: as many unknowns as values (exact). Three points: 6 values for
        # 5 unknowns, matched up to the Debye realization's difference from the analytic
        # band (measured 3.1e-7).
        assert fit.accepted and fit.maximum_error < (1e-10 if len(points) < 3 else 1e-6)
        assert isinstance(fit.model, DebyeDielectric) and fit.model.eps_inf >= 1
        assert min(fit.model.strengths) >= 0
        # Between and beyond the points the Debye realization (4 poles per decade) follows
        # the analytic band law: measured 1.4e-5 at most for two points.
        f = np.geomspace(1e4, 1e11, 701)
        np.testing.assert_allclose(fit.model.permittivity(f), reference.permittivity(f), rtol=1e-4)
    assert fit.edges_hz == (1e3, 1e8, 1e9, 1e10, 1e12) and len(fit.segment_strengths) == 4


def test_the_fit_satisfies_kramers_kronig_numerically():
    fit = fit_datasheet_dielectric([1e9, 1e10], [4.4, 4.2], [.016, .018])
    f = np.array([1e6, 1e8, 1e9, 3e9, 1e10, 1e11])
    predicted = kramers_kronig_real(fit.model, f, fit.model.eps_inf)
    # Measured 1.2e-7: the quadrature, not the model, limits the agreement.
    np.testing.assert_allclose(predicted, fit.model.permittivity(f).real, rtol=1e-6)
    # The same integral rejects a constant loss tangent: its loss implies a real part that
    # changes with frequency (by 0.35 between 1 MHz and 1 GHz here) while the model's is flat.
    constant = ConstantDielectric(4., .02)
    implied = kramers_kronig_real(constant, np.array([1e6, 1e9]), 4.)
    assert implied[0] - implied[1] > .3


def test_inconsistent_datasheet_points_return_the_closest_causal_model_with_errors():
    # Dk rising with frequency while lossy cannot come from a passive causal relaxation.
    fit = fit_datasheet_dielectric([1e9, 1e10], [3.5, 3.6], [.01, .01], max_error=.01)
    assert not fit.accepted and fit.maximum_error > .01
    np.testing.assert_array_equal(fit.dk, [3.5, 3.6])
    np.testing.assert_allclose(fit.predicted_dk/fit.dk - 1, fit.dk_error, rtol=0, atol=1e-15)
    assert fit.model.eps_inf >= 1 and min(fit.model.strengths) >= 0
    # A typical FR-4 datasheet pair is matched within its stated two-digit precision.
    fr4 = fit_datasheet_dielectric([1e9, 1e10], [4.4, 4.2], [.016, .018])
    assert fr4.accepted and fr4.maximum_error < .005


def test_a_causal_replacement_matches_the_constant_material_at_the_reference_and_stays_close():
    constant = ConstantDielectric(4., .02)
    replacement = causal_replacement(constant, 1e9)
    assert isinstance(replacement, WidebandDielectric)
    np.testing.assert_allclose(replacement.permittivity(1e9), constant.permittivity(1e9), rtol=1e-12)
    # Over one decade either side Dk moves by about (2/pi) tan_delta ln(10) relative (KK), and
    # Df by the same order: measured 2.93 % and 2.79 %; the bound below is 5 % above that.
    bound = 1.05*2/np.pi*.02*math.log(10)
    f = np.geomspace(1e8, 1e10, 201)
    eps = replacement.permittivity(f)
    assert np.max(abs(eps.real/4 - 1)) < bound
    assert np.max(abs(-eps.imag/eps.real/.02 - 1)) < bound
    assert causal_replacement(ConstantDielectric(3.), 1e9) == ConstantDielectric(3.)
    with pytest.raises(TypeError):
        causal_replacement(replacement, 1e9)


def test_the_lossy_line_precursor_falls_from_constant_tan_delta_to_causal_models():
    constant = ConstantDielectric(4., .02)
    replacement = causal_replacement(constant, 1e9)
    fit = fit_datasheet_dielectric([1e9, 1e10], [4.4, 4.2], [.016, .018])
    # Measured with a 100 ns window: 2.9e-3 (constant), 4.9e-5 (replacement), 1.8e-17 (fit);
    # the eye engine warns above 1e-4.
    assert precursor_area(constant) > 2e-3
    assert precursor_area(replacement) < 1e-4
    assert precursor_area(fit.model) < 1e-12
    # The replacement's residue is its slow low-frequency relaxation wrapping round the
    # window (2.6e-6 with 400 ns); the constant tangent's precursor does not shrink (2.9e-3).
    assert precursor_area(replacement, window=400e-9) < 5e-6
    assert precursor_area(constant, window=400e-9) > 2e-3


def test_the_fitted_model_is_an_ordinary_saved_and_extracted_debye_material():
    fit = fit_datasheet_dielectric([1e9, 1e10], [4.4, 4.2], [.016, .018])
    text = json.dumps(dielectric_to_dict(fit.model), allow_nan=False)
    restored = dielectric_from_dict(json.loads(text))
    f = np.array([1e8, 1e9, 1e10])
    np.testing.assert_array_equal(restored.permittivity(f), fit.model.permittivity(f))
    section = microstrip(width=.5e-3, substrate_height=1e-3, eps_r=4.4)
    sweep = dispersive_line(section, [1e9, 1e10], materials={'substrate': fit.model})
    assert np.all(np.isfinite(sweep.C)) and np.all(sweep.G[:, 0, 0] > 0)


@pytest.mark.parametrize('arguments', [
    dict(frequency_hz=[], dk=[], df=[]),
    dict(frequency_hz=[1e9, 1e9], dk=[4, 4], df=[.01, .01]),
    dict(frequency_hz=[1e10, 1e9], dk=[4, 4], df=[.01, .01]),
    dict(frequency_hz=[1e9], dk=[.5], df=[.01]),
    dict(frequency_hz=[1e9], dk=[4], df=[0.]),
    dict(frequency_hz=[1e9], dk=[4], df=[.01, .02]),
    dict(frequency_hz=[1e9], dk=[4], df=[.01], low_hz=1e9),
    dict(frequency_hz=[1e9], dk=[4], df=[.01], high_hz=1e9),
    dict(frequency_hz=[1e9], dk=[4], df=[.01], poles_per_decade=0),
    dict(frequency_hz=[1e9], dk=[4], df=[.01], poles_per_decade=True),
    dict(frequency_hz=[1e9], dk=[4], df=[float('nan')])], ids=lambda a: '-'.join(map(str, a)))
def test_invalid_datasheet_inputs_are_refused(arguments):
    with pytest.raises(ValueError):
        fit_datasheet_dielectric(**arguments)


def test_a_reduced_model_fits_the_time_domain_debye_engine_within_the_error_limit():
    from sipi import debye_rlgc_ladder_response
    points = ([1e9, 1e10], [4.4, 4.2], [.016, .018])
    full = fit_datasheet_dielectric(*points)
    assert full.full_model is None and full.reduction_error is None and len(full.model.strengths) == 36
    reduced = fit_datasheet_dielectric(*points, max_poles=4, band_hz=(1e8, 5e10))
    # Measured: three poles, 0.97 % largest Dk/Df difference over 0.1-50 GHz and at the points.
    assert reduced.accepted and len(reduced.model.strengths) == 3
    assert reduced.reduction_error <= .01 and reduced.maximum_error <= .01
    assert reduced.full_model.strengths == full.model.strengths and reduced.band_hz == (1e8, 5e10)
    # Independent check of the reported difference, on a finer grid than the fit's.
    f = np.geomspace(1e8, 5e10, 400)
    a, b = reduced.model.permittivity(f), full.model.permittivity(f)
    assert np.max(abs(a.real/b.real - 1)) < .0105
    assert np.max(abs((a.imag/a.real)/(b.imag/b.real) - 1)) < .0105
    assert precursor_area(reduced.model) < 1e-12
    # The engines take 1..4 poles; the full 36-pole model is refused, the reduced one runs.
    c_vacuum, inductance = 1/(C0*50*math.sqrt(4.2)), 50*math.sqrt(4.2)/C0
    time = np.linspace(0, 2e-9, 400)
    common = dict(R=0., L=inductance, G=0., length=.1, cells=16, source_resistance=50.,
                  load_resistance=50.)
    response = debye_rlgc_ladder_response(
        time, np.minimum(time/30e-12, 1.), C_inf=reduced.model.eps_inf*c_vacuum,
        delta_C=[s*c_vacuum for s in reduced.model.strengths],
        relaxation_hz=list(reduced.model.relaxation_hz), **common)
    assert response.total_power_balance_relative_error <= 1e-10
    with pytest.raises(ValueError, match='1..4'):
        debye_rlgc_ladder_response(
            time, np.minimum(time/30e-12, 1.), C_inf=full.model.eps_inf*c_vacuum,
            delta_C=[s*c_vacuum for s in full.model.strengths],
            relaxation_hz=list(full.model.relaxation_hz), **common)
    # One pole cannot follow the band: the best is returned, not accepted (measured 30 %).
    single = fit_datasheet_dielectric(*points, max_poles=1, band_hz=(1e8, 5e10))
    assert not single.accepted and len(single.model.strengths) == 1 and single.reduction_error > .1


@pytest.mark.parametrize('arguments', [dict(max_poles=5, band_hz=(1e8, 1e10)),
                                       dict(max_poles=0, band_hz=(1e8, 1e10)),
                                       dict(max_poles=True, band_hz=(1e8, 1e10)),
                                       dict(max_poles=3),
                                       dict(band_hz=(1e8, 1e10)),
                                       dict(max_poles=3, band_hz=(1e10, 1e8)),
                                       dict(max_poles=3, band_hz=(1e2, 1e10)),
                                       dict(max_poles=3, band_hz=(1e8, 1e13))],
                         ids=lambda a: '-'.join(map(str, a.values())))
def test_invalid_reduction_options_are_refused(arguments):
    with pytest.raises(ValueError):
        fit_datasheet_dielectric([1e9, 1e10], [4.4, 4.2], [.016, .018], **arguments)
