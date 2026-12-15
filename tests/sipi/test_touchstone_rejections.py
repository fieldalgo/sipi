# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Touchstone reader and writer: each malformed input is refused with its own reason.

Every case starts from a file the writer produced and the reader accepts, and
changes one thing, so the message names that change and nothing else.
"""
import numpy as np
import pytest

from sipi import LineNetwork
from sipi.touchstone import (TouchstoneNoise, compare_networks, dumps_touchstone,
                             read_touchstone)

F = np.array([1e9, 2e9])
S2 = np.array([[[.1+.2j, .8-.1j], [.8-.1j, .05j]]]*2)
NOISE = TouchstoneNoise([1e9, 2e9], [1., 1.2], [.3+.1j, .2j], [.2, .3])


def two_port():
    return LineNetwork(F, S2, np.array([50., 50.]), ('a', 'b'))


def four_port():
    s = np.array([np.eye(4)*.1 + .02*(np.ones((4, 4)) - np.eye(4))]*2, dtype=complex)
    return LineNetwork(F, s, np.full(4, 50.), ('p1', 'n1', 'p2', 'n2'))


V2 = dumps_touchstone(two_port())
V1 = dumps_touchstone(two_port(), version='1')
V2_NOISE = dumps_touchstone(two_port(), noise=NOISE, port_comments=False)
MIXED = dumps_touchstone(four_port(), mixed_mode_order=['D1,2', 'D3,4', 'C1,2', 'C3,4'])


def edit(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def data_rows(text):
    return [line for line in text.splitlines() if line[:1].isdigit()]


def test_the_unedited_files_are_read():
    assert read_touchstone(V2).network.port_names == ('port1', 'port2')
    assert read_touchstone(V1, ports=2).version == '1'
    assert read_touchstone(V2_NOISE, noise='keep').noise is not None
    assert read_touchstone(MIXED, mixed_mode='mixed-mode').mixed_mode_order == ('D1,2', 'D3,4', 'C1,2', 'C3,4')


REJECTED = {
    'zero port count': (lambda: edit(V2, '[Number of Ports] 2', '[Number of Ports] 0'),
                        'Touchstone counts must be positive integers'),
    'R without value': (lambda: edit(V2, '# Hz S RI R 50', '# Hz S RI R'),
                        'R needs a positive reference resistance'),
    'no option line': (lambda: edit(V2, '# Hz S RI R 50\n', ''),
                       'Touchstone option line is required first'),
    'keyword with underscore': (lambda: edit(V2, '[Matrix Format]', '[Matrix_Format]'),
                                'malformed Touchstone keyword$'),
    'keyword with two spaces': (lambda: edit(V2, '[Number of Ports]', '[Number  of Ports]'),
                                'malformed Touchstone keyword spacing'),
    '[End] with argument': (lambda: edit(V2, '[End]', '[End] now'),
                            r'\[End\] must follow network data without arguments'),
    'keyword after data': (lambda: edit(V2, '[End]', '[Begin Information]\n[End]'),
                           r'only \[Noise Data\] and \[End\] are supported after network data'),
    'ports not first': (lambda: edit(edit(V2, '[Number of Ports] 2\n', ''), '[Reference] 50 50',
                                     '[Reference] 50 50\n[Number of Ports] 2'),
                        r'\[Number of Ports\] must follow the option line'),
    'no frequency count': (lambda: edit(V2, '[Number of Frequencies] 2\n', ''),
                           r'\[Number of Frequencies\] is required before data'),
    'numbers before data': (lambda: edit(V2, '[Two-Port Data Order] 21_12',
                                         '[Two-Port Data Order] 21_12\n1 2 3'),
                            r'numeric data before \[Network Data\]'),
    'negative MA magnitude': (lambda: edit(dumps_touchstone(two_port(), data_format='MA'),
                                           '1000000000 0.22360679774997899', '1000000000 -0.22360679774997899'),
                              'MA magnitudes cannot be negative'),
    'noise row of four numbers': (lambda: edit(V2_NOISE, ' 0.29999999999999999', ''),
                                  r'noise rows need frequency, NFmin dB, \|Gamma_opt\|, angle and Rn'),
    'decreasing noise frequency': (lambda: edit(V2_NOISE, '\n2000000000 1.2', '\n500000000 1.2'),
                                   'noise data needs increasing frequencies'),
    'common mode without differential': (lambda: edit(MIXED, '[Mixed-Mode Order] D1,2 D3,4 C1,2 C3,4',
                                                      '[Mixed-Mode Order] C1,2 S1 S2 S3'),
                                         'common-mode pair 1,2 needs its differential entry'),
}


@pytest.mark.parametrize('case', sorted(REJECTED))
def test_one_change_is_refused_with_its_reason(case):
    make, message = REJECTED[case]
    with pytest.raises(ValueError, match=message):
        read_touchstone(make(), noise='keep', mixed_mode='mixed-mode' if 'mode' in case else None)


def test_version_one_two_port_rows_must_be_complete():
    # One frequency split over two lines is legal for 3+ ports only; nine
    # numbers as 3 + 6 avoid the five-number noise rows of version 1.
    rows = data_rows(V1)
    words = rows[0].split()
    text = edit(V1, rows[0], ' '.join(words[:3]) + '\n' + ' '.join(words[3:]))
    with pytest.raises(ValueError, match='version-1 one/two-port records need one complete row'):
        read_touchstone(text, ports=2)


def test_noise_is_two_port_only():
    one = LineNetwork(F, S2[:, :1, :1], np.array([50.]), ('a',))
    text = edit(dumps_touchstone(one), '[Number of Frequencies] 2',
                '[Number of Frequencies] 2\n[Number of Noise Frequencies] 1')
    text = edit(text, '[End]', '[Noise Data]\n1000000000 1 0.3 10 0.2\n[End]')
    with pytest.raises(ValueError, match='noise data is defined for two-port files only'):
        read_touchstone(text, noise='keep')


def test_port_name_arguments():
    with pytest.raises(ValueError, match='port_names must be a sequence, not a string'):
        read_touchstone(V2, port_names='ab')
    with pytest.raises(ValueError, match='port_names count must match the file'):
        read_touchstone(V2, port_names=['only'])
    assert read_touchstone(V2, port_names=['x', 'y']).network.port_names == ('x', 'y')


def test_mixed_mode_network_round_trip_is_exact():
    # A mixed-mode network is written in its own order and read back unchanged:
    # same S values and the 2Z (D) / Z/2 (C) references of one per-port Z.
    mixed = read_touchstone(MIXED, mixed_mode='mixed-mode').network
    assert mixed.basis == 'mixed-mode'
    np.testing.assert_array_equal(mixed.z_ref, [100., 100., 25., 25.])
    again = read_touchstone(dumps_touchstone(mixed, mixed_mode_order=list(mixed.port_names)),
                            mixed_mode='mixed-mode').network
    np.testing.assert_array_equal(again.s, mixed.s)
    np.testing.assert_array_equal(again.z_ref, mixed.z_ref)
    assert again.port_names == mixed.port_names
    # Single-ended back again: the conversion is orthogonal, so the original S
    # returns to rounding (M real orthogonal, entries 1/sqrt2).
    single = read_touchstone(MIXED, mixed_mode='single-ended').network
    np.testing.assert_allclose(single.s, four_port().s, rtol=0, atol=1e-15)


def test_writer_refusals():
    with pytest.raises(TypeError, match='dumps_touchstone requires a LineNetwork'):
        dumps_touchstone(S2)
    with pytest.raises(ValueError, match='mixed_mode_order must be a sequence of entries'):
        dumps_touchstone(four_port(), mixed_mode_order='D1,2 D3,4 C1,2 C3,4')
    mixed = read_touchstone(MIXED, mixed_mode='mixed-mode').network
    skewed = LineNetwork(mixed.frequency, mixed.s, np.array([100., 100., 30., 25.]),
                         mixed.port_names, 'mixed-mode')
    with pytest.raises(ValueError, match=r'mixed-mode references are not 2Z \(D\), Z/2 \(C\), Z \(S\)'):
        dumps_touchstone(skewed, mixed_mode_order=list(mixed.port_names))
    with pytest.raises(TypeError, match='noise must be TouchstoneNoise'):
        dumps_touchstone(two_port(), noise=dict(frequency=[1e9]))
    # 4290931844.828499 Hz has no decimal GHz text that reads back as the same double.
    odd = LineNetwork(np.array([4290931844.828499]), S2[:1], np.array([50., 50.]), ('a', 'b'))
    with pytest.raises(ValueError, match='is not exactly representable in this unit; write Hz'):
        dumps_touchstone(odd, frequency_unit='GHz')
    assert read_touchstone(dumps_touchstone(odd)).network.frequency[0] == 4290931844.828499


def test_noise_values_are_checked_when_built():
    with pytest.raises(ValueError, match='increasing frequencies and Rn >= 0'):
        TouchstoneNoise([2e9, 1e9], [1., 1.], [.1, .1], [.2, .2])
    with pytest.raises(ValueError, match='increasing frequencies and Rn >= 0'):
        TouchstoneNoise([1e9, 2e9], [1., 1.], [.1, .1], [.2, -.2])


def test_comparison_requires_networks():
    with pytest.raises(TypeError, match='comparison requires LineNetwork inputs'):
        compare_networks(two_port(), S2)
