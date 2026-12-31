# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""PAM4 eyes: Gray mapping, no-ISI SER/BER closed forms, RC worst case and RLM."""
import numpy as np
import pytest
from scipy.special import ndtr

from sipi.eye_engine import TimeGrid, TimeResponse
from sipi.eye_diagram import (pam4_bit_eye, pam4_levels, pam4_peak_distortion,
                              pam4_statistical_eye, pam4_symbols, prbs)
from test_eye_diagram import UI, rc_pulse


def test_gray_mapping_levels_and_odd_patterns():
    np.testing.assert_array_equal(pam4_symbols([0, 0, 0, 1, 1, 1, 1, 0]), [0, 1, 2, 3])
    np.testing.assert_array_equal(pam4_symbols([1, 0, 1]), [3, 2, 1])   # used twice
    np.testing.assert_array_equal(pam4_levels(), [-1, -1/3, 1/3, 1])
    with pytest.raises(ValueError):
        pam4_levels(1.)


@pytest.mark.parametrize('inner', [1/3, .3], ids=['equal', 'rlm-0.9'])
def test_no_isi_maps_are_gaussian_tails(inner):
    # One 0.3 V cursor, amplitude 0.5 V, noise 20 mV. Each threshold map is
    # [Q((v-L_i c0)/s) + Q((L_(i+1) c0-v)/s)]/8 at every voltage: measured
    # relative difference 0. At equally spaced midpoints the three maps sum to
    # BER = 0.75 Q(d/2s) (SER 1.5 Q(d/2s)).
    g = TimeGrid(UI, 32, 8)
    values = np.zeros(g.count)
    values[g.pre_samples+16] = .3
    amplitude, sigma = .5, .02
    eye = pam4_statistical_eye(TimeResponse(g, g.time, values, 'pulse'), amplitude=amplitude,
                               inner_level=inner, noise_sigma=sigma, voltage_bins=301)
    levels = pam4_levels(inner)*amplitude*.3
    v = eye.voltage
    exact = np.array([(ndtr(-(v-levels[i])/sigma)+ndtr(-(levels[i+1]-v)/sigma))/8
                      for i in range(3)])
    np.testing.assert_allclose(eye.ber[:, 32, :], exact, rtol=1e-12, atol=0)
    if inner == 1/3:
        d = levels[1]-levels[0]
        mid = (levels[:-1]+levels[1:])/2
        total = sum((ndtr(-(m-levels[i])/sigma)+ndtr(-(levels[i+1]-m)/sigma))/8
                    for i, m in enumerate(mid))
        assert abs(total/(.75*ndtr(-d/(2*sigma)))-1) < 1e-14


@pytest.mark.parametrize('inner', [1/3, .3], ids=['equal', 'rlm-0.9'])
def test_rc_worst_case_eyes(inner):
    # Phase-0 cursors (1-a)a^j: eye i height (L(i+1)-L(i))(1-a) - 2a, exact.
    # PRBS15 bit pairs miss some extreme-level runs: bit eye above the worst
    # case by at most 4.1e-7 (an a^6-order term). Noiseless statistical eyes
    # match the worst-case width and are within one voltage bin in height.
    a = np.exp(-1/.4)
    pulse = rc_pulse(.4*UI)
    levels = pam4_levels(inner)
    worst = pam4_peak_distortion(pulse, inner_level=inner)
    bit = pam4_bit_eye(pulse, prbs(15), inner_level=inner)
    stat = pam4_statistical_eye(pulse, inner_level=inner, target_ber=1e-300, voltage_bins=1024)
    step = stat.voltage[1]-stat.voltage[0]
    for i in range(3):
        assert abs(worst.eyes[i].heights[32]-((levels[i+1]-levels[i])*(1-a)-2*a)) < 1e-14
        gap = bit.eyes[i].heights-worst.eyes[i].heights
        assert np.all(gap >= -1e-12) and np.max(gap) < 1e-6
        assert stat.eyes[i].width == np.count_nonzero(worst.eyes[i].heights > 0)/32
        assert abs(stat.eyes[i].height-worst.eyes[i].height) <= step
    if inner != 1/3:     # unequal spacing: the middle eye differs from the outer ones
        assert worst.eyes[1].height < worst.eyes[0].height == pytest.approx(worst.eyes[2].height)


def test_pam4_dfe_removes_level_weighted_cursors():
    # Ideal DFE with n taps: remaining worst ISI 2*a^(n+1) per eye.
    a = np.exp(-1/.4)
    pulse = rc_pulse(.4*UI)
    for taps in (1, 2):
        worst = pam4_peak_distortion(pulse, dfe_taps=taps)
        bit = pam4_bit_eye(pulse, prbs(15), dfe_taps=taps)
        for i in range(3):
            assert abs(worst.eyes[i].heights[32]-(2/3*(1-a)-2*a**(taps+1))) < 1e-14
            assert np.all(bit.eyes[i].heights >= worst.eyes[i].heights-1e-12)


def test_nrz_results_have_one_eye_in_eyes_like_pam4():
    # 1D-1: NRZ results gain a read-only `eyes` attribute holding their one eye, so
    # code written for the PAM4 `eyes` tuples reads NRZ results too. Nothing else changes.
    from dataclasses import fields
    from sipi.eye_diagram import (BitEye, EyeOpening, PeakDistortion, StatisticalEye,
                                  bit_eye, peak_distortion, statistical_eye)
    pulse = rc_pulse(.4*UI)
    bits = prbs(7)
    bit = bit_eye(pulse, bits)
    pda = peak_distortion(pulse)
    stat = statistical_eye(pulse, noise_sigma=.01, voltage_bins=256)
    assert len(bit.eyes) == 1 and bit.eyes[0] is bit.metrics
    assert len(pda.eyes) == 1 and pda.eyes[0] is pda.metrics
    assert stat.eyes == (EyeOpening(stat.best_phase, stat.height, stat.width),)
    for cls in (BitEye, PeakDistortion, StatisticalEye):
        assert 'eyes' not in {f.name for f in fields(cls)}    # a property, not a field
    smallest = lambda result: min(e.height for e in result.eyes)
    assert smallest(bit) == bit.metrics.height
    assert smallest(stat) == stat.height
    pam4 = pam4_bit_eye(pulse, bits)
    assert len(pam4.eyes) == 3 and np.isfinite(smallest(pam4))
