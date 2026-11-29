# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Eye masks: geometry, exact violation counts, closed-form margins."""
import numpy as np
import pytest

from sipi.eye_diagram import (EyeMask, bit_eye, pam4_bit_eye, pam4_levels, pam4_statistical_eye,
                              prbs, statistical_eye)
from test_eye_diagram import UI, rc, rc_pulse

TAU = .4*UI


def test_hexagon_and_polygon_rules():
    m = EyeMask.hexagon(.6, .4, .2)
    low, high = m.interval(np.array([-.3, -.2, 0., .1, .25, .4]))
    np.testing.assert_allclose(low, [0., -.1, -.2, -.2, -.05, np.inf], atol=1e-15)
    np.testing.assert_allclose(high, [0., .1, .2, .2, .05, -np.inf], atol=1e-15)
    for bad in ([[0, 0], [1, 0], [0, 1]],                       # centre on the edge
                [[-1, -1], [1, 1], [1, -1], [-1, 1]],           # self-intersecting
                [[1, 1], [2, 1], [2, 2]]):                      # centre outside
        with pytest.raises(ValueError):
            EyeMask(bad)
    with pytest.raises(ValueError):
        EyeMask.hexagon(.5, .4, .5)


def brute(bits, phases):
    """Direct sum y_k(phase) = sum_j a_(k-j) p(T + phase + j T) of the exact RC pulse."""
    a = 2.*bits-1
    k = np.arange(len(bits))
    y = np.zeros((len(phases), len(bits)))
    for j in range(-2, 60):
        y += rc(UI*(1+phases+j), TAU)[:, None]*a[(k-j) % len(bits)][None, :]
    return y


@pytest.mark.parametrize('width,height,centre', [(.5, .4, 0.), (.8, 1.5, 0.), (.4, .3, -.1)],
                         ids=['inside', 'intruding', 'offset'])
def test_bit_eye_mask_counts_and_margin(width, height, centre):
    # Violations: samples strictly inside, counted from an independent direct
    # sum of the exact RC pulse. Margin: the smallest signed vertical distance
    # of a sample to the mask edge (negative inside).
    bits = prbs(9)
    mask = EyeMask.hexagon(width, height)
    eye = bit_eye(rc_pulse(TAU), bits, mask=mask, mask_centre_ui=centre)
    phases = np.arange(-32, 32)/32
    y = brute(bits, phases)
    low, high = mask.interval(phases-centre)
    inside = (y > low[:, None]) & (y < high[:, None])
    reach = np.isfinite(low)
    distance = np.maximum(low[reach, None]-y[reach], y[reach]-high[reach, None])
    result = eye.mask
    assert result.violations == int(inside.sum())
    assert abs(result.margin_v-distance.min()) < 1e-12
    assert result.passed == (inside.sum() == 0) == (result.margin_v >= 0)
    assert result.centre_v == 0. and result.passed == ((width, height) != (.8, 1.5))


def middle(metrics):
    open_ = metrics.phase[metrics.heights > 0]
    return float(np.round((open_.min()+open_.max())/2*32)/32)


def test_statistical_mask_matches_noiseless_bit_margin():
    # Noiseless BER-0 region vs the worst-case traces, masks centred in the
    # open phase run (the RC eye is open from about -0.97 to 0 UI): margins
    # agree within one voltage bin, and pass/fail agree. (At a zero-height
    # mask tip in a closed part of the eye, sampled traces and the BER region
    # legitimately differ.)
    pulse = rc_pulse(TAU)
    centre = middle(bit_eye(pulse, prbs(9)).metrics)
    for mask in (EyeMask.hexagon(.5, .4), EyeMask.hexagon(.8, 1.5)):
        bit = bit_eye(pulse, prbs(15), mask=mask, mask_centre_ui=centre).mask
        stat = statistical_eye(pulse, target_ber=1e-300, voltage_bins=1024, mask=mask,
                               mask_centre_ui=centre)
        step = stat.voltage[1]-stat.voltage[0]
        assert stat.mask.violations is None and stat.mask.passed == bit.passed
        assert abs(stat.mask.margin_v-bit.margin_v) <= step


def test_pam4_masks_centre_on_level_midpoints():
    pulse = rc_pulse(TAU)
    mask = EyeMask.hexagon(.3, .1)
    centre = middle(pam4_bit_eye(pulse, prbs(9)).eyes[1])
    bit = pam4_bit_eye(pulse, prbs(15), mask=mask, mask_centre_ui=centre)
    stat = pam4_statistical_eye(pulse, target_ber=1e-300, voltage_bins=1024, mask=mask,
                                mask_centre_ui=centre)
    c0 = 1-np.exp(-UI/TAU)
    levels = pam4_levels()
    step = stat.voltage[1]-stat.voltage[0]
    for i in range(3):
        assert abs(bit.masks[i].centre_v-c0*(levels[i]+levels[i+1])/2) < 1e-15
        assert bit.masks[i].passed and stat.masks[i].passed
        assert abs(stat.masks[i].margin_v-bit.masks[i].margin_v) <= step


def ibeam(scale):
    """Non-convex I-beam: two bars joined by a web through the centre; beside
    the web a phase crosses the mask in two intervals."""
    p = [(-.3, .2), (.3, .2), (.3, .15), (.05, .15), (.05, -.15), (.3, -.15), (.3, -.2),
         (-.3, -.2), (-.3, -.15), (-.05, -.15), (-.05, .15), (-.3, .15)]
    return EyeMask([[x, y*scale] for x, y in p])


def ray_inside(points, x, y):
    """Independent horizontal ray-casting point-in-polygon (even-odd)."""
    inside = False
    for (x1, y1), (x2, y2) in zip(points, np.roll(points, -1, axis=0)):
        if (y1 > y) != (y2 > y) and x < x1+(y-y1)*(x2-x1)/(y2-y1):
            inside = not inside
    return inside


@pytest.mark.parametrize('scale', [1., 5.], ids=['clear', 'intruding'])
def test_non_convex_mask_matches_brute_force(scale):
    # Violations by ray casting on every sample; margin = signed vertical
    # distance to the nearest boundary crossing at the sample's phase.
    bits = prbs(9)
    mask = ibeam(scale)
    assert not mask.convex
    centre = middle(bit_eye(rc_pulse(TAU), bits).metrics)
    eye = bit_eye(rc_pulse(TAU), bits, mask=mask, mask_centre_ui=centre)
    phases = np.arange(-32, 32)/32
    y = brute(bits, phases)
    pts = mask.points
    count, best = 0, np.inf
    for row, phase in enumerate(phases):
        t = phase-centre
        cuts = [y1+(t-x1)*(y2-y1)/(x2-x1) for (x1, y1), (x2, y2) in zip(pts, np.roll(pts, -1, axis=0))
                if min(x1, x2) <= t < max(x1, x2)]
        if not cuts:
            continue
        for v in y[row]:
            inside = ray_inside(pts, t, v)
            count += inside
            d = min(abs(v-c) for c in cuts)
            best = min(best, -d if inside else d)
    assert eye.mask.violations == count
    assert abs(eye.mask.margin_v-best) < 1e-12
    assert (count == 0) == (scale == 1.)
    low, high = mask.intervals([.2])
    assert np.isfinite(low).sum() == 2                         # two intervals beside the web
    stat = statistical_eye(rc_pulse(TAU), target_ber=1e-300, voltage_bins=1024, mask=mask,
                           mask_centre_ui=centre)
    assert stat.mask.passed == eye.mask.passed
    assert abs(stat.mask.margin_v-eye.mask.margin_v) <= stat.voltage[1]-stat.voltage[0]


def test_simple_polygon_rules():
    with pytest.raises(ValueError, match='simple polygon'):
        EyeMask([[-1, -1], [1, 1], [1, -1], [-1, 1]])             # bow tie crosses itself
    with pytest.raises(ValueError, match='simple polygon'):        # centre in the notch
        EyeMask([[-1, -1], [1, -1], [1, 1], [.2, 1], [0, -.5], [-.2, 1], [-1, 1]])
    assert EyeMask.hexagon(.5, .4).convex
