# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Deterministic equalization search: closed forms, brute force and limits."""
import numpy as np
import pytest

from sipi.eye_engine import TimeGrid, gaussian_limit, pulse_response
from sipi.eye_diagram import (CtleSetting, EyeCancelled, ctle_spectrum, pam4_peak_distortion,
                              peak_distortion, search_equalization, statistical_eye, tx_ffe)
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


def test_dfe_tap_count_search_follows_the_rc_closed_form():
    # n ideal DFE taps on the exact RC pulse (cursors (1-a)a^k): height 2((1-a) - a^(n+1));
    # more taps never lower it here, and the search returns the largest count.
    pulse = rc_pulse(.4*UI)
    result = search_equalization(lambda gain: pulse, dfe_tap_counts=list(range(6)), post_cursors=40)
    for n, row in enumerate(result.candidates):
        assert row.dfe_taps == n and abs(row.height-2*((1-A)-A**(n+1))) < 1e-14
    assert result.best == 5
    fixed = search_equalization(lambda gain: pulse, dfe_taps=3, post_cursors=40)
    listed = search_equalization(lambda gain: pulse, dfe_tap_counts=[3], post_cursors=40)
    assert listed.candidates[0].height == fixed.candidates[0].height


def test_ctle_settings_search_matches_brute_force_and_order():
    g = TimeGrid(UI, 16, 64)
    f = g.frequency
    channel = gaussian_limit(f, 30e-12).spectrum/(1+1j*f/1.2e9)
    settings = [CtleSetting(gain, fz, 3e9, 8e9, gain2, 2e8)
                for gain in (-9., -3.) for gain2 in (-4., 0.) for fz in (1.5e9, 2.5e9)]
    ffe = [([1., -.1], 0), ([1.], 0)]
    result = search_equalization(lambda s: pulse_response(g, channel*s.spectrum(f)), ctle=settings,
                                 ffe=ffe, dfe_tap_counts=[0, 2])
    brute = [peak_distortion(tx_ffe(pulse_response(g, channel*s.spectrum(f)), taps, main),
                             dfe_taps=n).metrics.height
             for s in settings for taps, main in ffe for n in (0, 2)]
    assert [c.height for c in result.candidates] == brute
    assert [(c.ctle, c.dfe_taps) for c in result.candidates] == [
        (s, n) for s in settings for _ in ffe for n in (0, 2)]
    assert result.candidates[0].ctle_dc_gain_db == -9.
    assert result.best == brute.index(max(brute))
    tie = search_equalization(lambda s: pulse_response(g, channel*s.spectrum(f)),
                              ctle=[settings[0], settings[0]], dfe_tap_counts=[1, 1])
    assert tie.best == 0


def test_second_ctle_form_reduces_to_annex_93a_and_matches_its_formula():
    f = np.array([0., 1e8, 2e9, 2e10])
    h93 = ctle_spectrum(f, dc_gain_db=-6., fz=2e9, fp1=3e9, fp2=8e9)
    assert np.max(np.abs(ctle_spectrum(f, dc_gain_db=-6., fz=2e9, fp1=3e9, fp2=8e9, dc_gain2_db=0.,
                                       f_lf=2e8)-h93)/np.abs(h93)) <= 1e-15
    hand = h93*(10**(-4/20)+1j*f/2e8)/(1+1j*f/2e8)
    got = CtleSetting(-6., 2e9, 3e9, 8e9, -4., 2e8).spectrum(f)
    assert np.max(np.abs(got-hand)/np.abs(hand)) <= 1e-14
    assert abs(got[0]-10**(-10/20)) <= 1e-14
    with pytest.raises(ValueError, match='go together'):
        ctle_spectrum(f, dc_gain_db=0., fz=1e9, fp1=2e9, fp2=4e9, dc_gain2_db=0.)


def test_extended_search_limits_are_checked_before_work():
    pulse = rc_pulse(.4*UI)
    calls = []

    def make(gain):
        calls.append(gain)
        return pulse
    for kwargs, message in ((dict(ffe=[([1.], 0)]*129, dfe_tap_counts=[0, 1]), 'not 258'),
                            (dict(dfe_tap_counts=[]), 'not 0'),
                            (dict(dfe_tap_counts=[50], post_cursors=40), 'exceed post_cursors'),
                            (dict(ctle=[CtleSetting(0., 1e9, 2e9, 4e9)], ctle_dc_gains_db=[0.]),
                             'not both'),
                            (dict(ctle=[0.]), 'CtleSetting')):
        with pytest.raises(ValueError, match=message):
            search_equalization(make, **kwargs)
    assert calls == []
    with pytest.raises(EyeCancelled):
        search_equalization(make, dfe_tap_counts=[0, 1, 2], max_seconds=1e-9)


def test_search_and_ctle_inputs_are_checked_with_value_errors():
    pulse = rc_pulse(.4*UI)
    for kwargs, message in ((dict(ffe=[([1., -.1], 1.5)]), 'ffe main'),
                            (dict(ffe=[([1., -.1], 2)]), 'ffe main'),
                            (dict(ctle_dc_gains_db=['high']), 'ctle_dc_gains_db'),
                            (dict(objective='statistical', statistical=dict(noise=.1)), 'unknown keywords'),
                            (dict(statistical=[('rj', .01)]), 'dict')):
        with pytest.raises(ValueError, match=message):
            search_equalization(lambda gain: pulse, **kwargs)
    f = np.array([1e9, 2e9])
    with pytest.raises(ValueError, match='one real number'):
        ctle_spectrum(f, dc_gain_db=[0., 1.], fz=1e9, fp1=2e9, fp2=4e9)
    with pytest.raises(ValueError, match='one real number'):
        ctle_spectrum(f, dc_gain_db=0., fz=1e9, fp1=2e9, fp2=4e9, dc_gain2_db=[0., 1.], f_lf=1e8)


@pytest.mark.parametrize('taps', range(6))
def test_dfe_limit_follows_the_rc_closed_form(taps):
    # b_max on the exact RC pulse (cursors (1-a)a^k): each weight is min(c_k, L c_0), so the
    # worst-case height is 2((1-a) - (1-a) sum_{k<=n} max(a^k - L, 0) - a^(n+1)).
    pulse = rc_pulse(.4*UI)
    for limit in (0., .01, .05, 1.):
        height = peak_distortion(pulse, dfe_taps=taps, post_cursors=40, dfe_limit=limit).metrics.height
        expected = 2*((1-A)-(1-A)*sum(max(A**k-limit, 0) for k in range(1, taps+1))-A**(taps+1))
        assert abs(height-expected) < 1e-14


def test_dfe_limit_edges_equal_no_limit_and_no_dfe_exactly():
    pulse = rc_pulse(.4*UI)
    free = peak_distortion(pulse, dfe_taps=3, post_cursors=40)
    wide = peak_distortion(pulse, dfe_taps=3, post_cursors=40, dfe_limit=1.)
    assert wide.metrics.height == free.metrics.height and np.array_equal(wide.dfe_weights, free.dfe_weights)
    none = peak_distortion(pulse, post_cursors=40)
    zero = peak_distortion(pulse, dfe_taps=3, post_cursors=40, dfe_limit=[0., 0., 0.])
    assert zero.metrics.height == none.metrics.height and not np.any(zero.dfe_weights)
    for limit, message in ((-.1, '>= 0'), ([.1, .1], 'one per DFE tap'), ([[.1]], 'one per DFE tap')):
        with pytest.raises(ValueError, match=message):
            peak_distortion(pulse, dfe_taps=3, post_cursors=40, dfe_limit=limit)
    with pytest.raises(ValueError, match='one number'):
        search_equalization(lambda gain: pulse, dfe_tap_counts=[1, 2], dfe_limit=[.1, .1])
    listed = search_equalization(lambda gain: pulse, dfe_tap_counts=[1, 2], dfe_limit=.05, post_cursors=40)
    assert [c.height for c in listed.candidates] == [
        peak_distortion(pulse, dfe_taps=n, dfe_limit=.05, post_cursors=40).metrics.height for n in (1, 2)]
