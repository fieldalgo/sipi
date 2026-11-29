# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Deterministic equalization search: closed forms, brute force and limits."""
import numpy as np
import pytest

from sipi.eye_engine import TimeGrid, gaussian_limit, pulse_response
from sipi.eye_diagram import (ctle_spectrum, pam4_peak_distortion, peak_distortion,
                              search_equalization, statistical_eye, tx_ffe)
from test_eye_diagram import UI, rc_pulse

A = np.exp(-1/.4)


def test_ffe_search_finds_the_exact_rc_cancellation():
    # Taps [1, -x] on the exact RC pulse: worst-case height 2(1-a) - 2|a-x|
    # (the RC cursors sum to 1); the search returns x = a, height 2(1-a).
    pulse = rc_pulse(.4*UI)
    xs = [0., A/2, A, 1.5*A]
    result = search_equalization(lambda gain: pulse, ffe=[([1., -x], 0) for x in xs])
    assert result.best == 2 and result.best_candidate.ffe_taps == (1., -A)
    for x, row in zip(xs, result.candidates):
        assert abs(row.height-(2*(1-A)-2*abs(A-x))) < 1e-14
        assert row.ctle_dc_gain_db is None and row.ffe_main == 0


def test_ties_go_to_the_first_candidate_and_order_is_fixed():
    pulse = rc_pulse(.4*UI)
    result = search_equalization(lambda gain: pulse, ffe=[([1., -A], 0), ([1., -A], 0), ([1.], 0)])
    assert result.best == 0
    again = search_equalization(lambda gain: pulse, ffe=[([1., -A], 0), ([1., -A], 0), ([1.], 0)])
    assert again == result


def test_ctle_gain_grid_with_statistical_objective_matches_brute_force():
    g = TimeGrid(UI, 16, 64)
    f = g.frequency
    channel = gaussian_limit(f, 30e-12).spectrum/(1+1j*f/1.2e9)      # a slow pole
    gains = [-12., -9., -6., -3., 0.]

    def make(gain):
        return pulse_response(g, channel*ctle_spectrum(f, dc_gain_db=gain, fz=1.2e9, fp1=8e9,
                                                       fp2=20e9))
    stat = dict(noise_sigma=5e-3, rj=0., dj=0., sj=0., voltage_bins=256, isi_oversample=8,
                target_ber=1e-9)
    result = search_equalization(make, ctle_dc_gains_db=gains, ffe=[([1.], 0), ([1., -.2], 0)],
                                 objective='statistical', statistical=stat, post_cursors=40)
    expected = [statistical_eye(tx_ffe(make(gain), taps, 0), post_cursors=40, **stat).height
                for gain in gains for taps in ([1.], [1., -.2])]
    assert [row.height for row in result.candidates] == expected
    assert result.best == int(np.argmax(expected))
    assert [row.ctle_dc_gain_db for row in result.candidates] == [x for x in gains for _ in (0, 1)]


def test_pam4_objective_is_the_smallest_eye_and_limits():
    pulse = rc_pulse(.4*UI)
    result = search_equalization(lambda gain: pulse, ffe=[([1.], 0), ([1., -A], 0)],
                                 modulation='pam4', inner_level=.3)
    for row, taps in zip(result.candidates, ([1.], [1., -A])):
        eyes = pam4_peak_distortion(tx_ffe(pulse, taps, 0), inner_level=.3).eyes
        assert row.height == min(e.height for e in eyes)
    with pytest.raises(ValueError, match='candidates'):
        search_equalization(lambda gain: pulse, ctle_dc_gains_db=list(range(17)),
                            ffe=[([1.], 0)]*16)
    with pytest.raises(ValueError, match='statistical'):
        search_equalization(lambda gain: pulse, objective='statistical')
