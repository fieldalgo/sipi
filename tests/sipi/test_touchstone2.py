# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Touchstone 2.0 keywords, mixed-mode order, noise data and version round trips."""
import numpy as np
import pytest

from sipi import LineNetwork, rlgc_network
from sipi.touchstone import TouchstoneNoise, dumps_touchstone, loads_touchstone, read_touchstone


def network(n, *, symmetric=False, refs=None, f=(1e6, 2.5e8, 1.234567891e9)):
    grid = np.arange(1, n*n+1, dtype=float).reshape(n, n)
    base = (grid + 1j*(grid[::-1] - .5))/(3*n*n)
    if symmetric:
        base = (base + base.T)/2
    s = np.stack([base*(1 - .1*k) for k in range(len(f))])
    return LineNetwork(list(f), s, [50.]*n if refs is None else refs, tuple(f'p{i+1}' for i in range(n)))


def coupled():
    L = [[400e-9, 80e-9], [80e-9, 400e-9]]
    C = [[160e-12, -20e-12], [-20e-12, 160e-12]]
    return rlgc_network([1e7, 1e9, 3e9], R=[[3., .4], [.4, 3.]], L=L, G=[[1e-3, 0.], [0., 1e-3]], C=C,
                        length=.05, names=['p', 'n'])


# A small file written by hand in the 2.0 layout: information block, references
# continued on a second line, Lower matrix, comments and blank lines.
HAND = """! hand-written synthetic three-port
[Version] 2.0
# MHz S RI R 50
[Number of Ports] 3
[Number of Frequencies] 2
[Reference] 50 75
  60
[Matrix Format] Lower
[Begin Information]
free text the reader skips
[End Information]
[Network Data]
! f   S11       S21       S22       S31       S32       S33
100   0.1 0.0   0.2 -0.1  0.3 0.0   0.4 0.1   0.5 0.2   0.6 -0.3

200   0.1 0.01  0.2 -0.2
      0.3 0.02  0.4 0.2   0.5 0.3   0.6 -0.4
[End]
"""


def test_hand_written_version2_file():
    data = read_touchstone(HAND)
    net = data.network
    assert data.version == '2.0' and data.matrix_format == 'lower' and data.data_format == 'RI'
    assert data.file_references == (50., 75., 60.) and net.z_ref.tolist() == [50., 75., 60.]
    assert net.frequency.tolist() == [1e8, 2e8]
    expected = np.array([[.1, .2-.1j, .4+.1j], [.2-.1j, .3, .5+.2j], [.4+.1j, .5+.2j, .6-.3j]])
    np.testing.assert_array_equal(net.s[0], expected)
    np.testing.assert_array_equal(net.s[1], net.s[1].T)  # Lower restores the symmetric matrix
    # The old entry point reads the same network.
    np.testing.assert_array_equal(loads_touchstone(HAND).s, net.s)


def test_defaults_are_byte_identical_to_the_existing_writer():
    for n in (1, 2, 3, 4):
        net = network(n)
        assert dumps_touchstone(net) == net.touchstone()


@pytest.mark.parametrize('n', [1, 2, 3, 4])
@pytest.mark.parametrize('unit', ['Hz', 'kHz', 'MHz', 'GHz'])
def test_version1_and_version2_round_trips_are_exact_in_ri(n, unit):
    net = network(n)
    v1 = dumps_touchstone(net, version='1', frequency_unit=unit)
    assert not v1.startswith('[Version]') and '[' not in v1
    if n >= 3:  # at most four complex pairs on a version-1 line
        assert all(len(line.split()) <= 9 for line in v1.splitlines() if not line.startswith(('#', '!')))
    first = read_touchstone(v1, ports=n, port_names=net.port_names)
    assert first.version == '1'
    np.testing.assert_array_equal(first.network.s, net.s)
    np.testing.assert_array_equal(first.network.frequency, net.frequency)
    v2 = dumps_touchstone(first.network, frequency_unit=unit)
    second = read_touchstone(v2, port_names=net.port_names)
    assert dumps_touchstone(second.network, version='1', frequency_unit=unit) == v1  # bytes back
    if n == 2:
        other = dumps_touchstone(net, two_port_order='12_21')
        assert '[Two-Port Data Order] 12_21' in other
        np.testing.assert_array_equal(read_touchstone(other).network.s, net.s)


@pytest.mark.parametrize('form', ['MA', 'DB'])
def test_magnitude_angle_formats_round_trip_numerically(form):
    for version in ('1', '2.0'):
        net = network(3)
        text = dumps_touchstone(net, version=version, data_format=form)
        back = read_touchstone(text, ports=3).network
        np.testing.assert_allclose(back.s, net.s, rtol=1e-14, atol=1e-16)
    zero = LineNetwork([1e6], np.zeros((1, 1, 1)), [50.], ('p',))
    with pytest.raises(ValueError, match='DB format cannot represent an exactly zero'):
        dumps_touchstone(zero, data_format='DB')


@pytest.mark.parametrize('matrix', ['lower', 'upper'])
def test_triangular_formats_restore_symmetric_matrices(matrix):
    net = network(4, symmetric=True, refs=[40., 50., 60., 70.])
    text = dumps_touchstone(net, matrix_format=matrix)
    assert f'[Matrix Format] {matrix.capitalize()}' in text
    back = read_touchstone(text).network
    np.testing.assert_array_equal(back.s, net.s)
    assert back.z_ref.tolist() == [40., 50., 60., 70.]
    with pytest.raises(ValueError, match='exactly equal to its transpose'):
        dumps_touchstone(network(4), matrix_format=matrix)
    with pytest.raises(ValueError, match='need version 2.0'):
        dumps_touchstone(net, matrix_format=matrix, version='1')


def test_per_port_references_need_version2():
    net = network(3, refs=[40., 50., 60.])
    assert '[Reference] 40 50 60' in dumps_touchstone(net)
    with pytest.raises(ValueError, match='version 1 has one reference resistance'):
        dumps_touchstone(net, version='1')


ORDER = ['D1,2', 'D3,4', 'C1,2', 'C3,4']


def test_mixed_mode_file_inverts_the_existing_mixed_mode_conversion():
    single = coupled()
    mixed = single.mixed_mode()
    text = dumps_touchstone(single, mixed_mode_order=ORDER)
    assert '[Mixed-Mode Order] D1,2 D3,4 C1,2 C3,4' in text and '[Reference] 50 50 50 50' in text
    kept = read_touchstone(text, mixed_mode='mixed-mode')
    assert kept.mixed_mode_order == tuple(ORDER) and kept.network.basis == 'mixed-mode'
    assert kept.network.port_names == tuple(ORDER)
    assert kept.network.z_ref.tolist() == [100., 100., 25., 25.] == mixed.z_ref.tolist()
    np.testing.assert_allclose(kept.network.s, mixed.s, rtol=0, atol=1e-15)
    back = read_touchstone(text, mixed_mode='single-ended', port_names=single.port_names)
    assert back.network.basis == 'single-ended' and back.network.z_ref.tolist() == [50.]*4
    np.testing.assert_allclose(back.network.s, single.s, rtol=0, atol=1e-15)
    # Writing the mixed-mode network itself gives the same data.
    direct = read_touchstone(dumps_touchstone(mixed, mixed_mode_order=ORDER), mixed_mode='mixed-mode')
    np.testing.assert_array_equal(direct.network.s, mixed.s)
    # Default reading asks for a choice, as the old reader rejected the keyword.
    for reader in (lambda: read_touchstone(text), lambda: loads_touchstone(text)):
        with pytest.raises(ValueError, match='needs an explicit choice'):
            reader()
    with pytest.raises(ValueError, match='only to files with'):
        read_touchstone(single.touchstone(), mixed_mode='single-ended')


def test_mixed_order_with_a_single_ended_port_and_reversed_pair():
    # Ports 1 and 3 form the pair with port 3 positive; port 2 stays single-ended.
    net = network(3, symmetric=True)
    text = dumps_touchstone(net, mixed_mode_order=['D3,1', 'S2', 'C3,1'])
    mixed = read_touchstone(text, mixed_mode='mixed-mode').network
    assert mixed.port_names == ('D3,1', 'S2', 'C3,1') and mixed.z_ref.tolist() == [100., 50., 25.]
    # Independent check of one entry: Sdd = (S33 - S31 - S13 + S11)/2 for the pair (3+, 1-).
    s = net.s
    np.testing.assert_allclose(mixed.s[:, 0, 0], (s[:, 2, 2] - s[:, 2, 0] - s[:, 0, 2] + s[:, 0, 0])/2, atol=1e-16)
    back = read_touchstone(text, mixed_mode='single-ended').network
    np.testing.assert_allclose(back.s, net.s, atol=1e-16)


@pytest.mark.parametrize('order,message', [
    ('D1,2 D3,4 C1,2', 'one entry per matrix row'),
    ('D1,2 D3,4 C1,2 S4', 'needs its common-mode entry'),
    ('D1,2 C1,2 S3 S3', 'duplicate'),
    ('D1,2 C1,2 S2 S3', 'every physical port exactly once'),
    ('D1,5 C1,5 S2 S3', 'invalid port'),
    ('D1,2 C1,2 X3 S4', 'malformed'),
    ('D1,1 C1,1 S3 S4', 'invalid port'),
])
def test_malformed_mixed_mode_orders_are_rejected(order, message):
    text = dumps_touchstone(coupled(), mixed_mode_order=ORDER).replace('D1,2 D3,4 C1,2 C3,4', order)
    with pytest.raises(ValueError, match=message):
        read_touchstone(text, mixed_mode='mixed-mode')


def test_mixed_mode_pairs_need_a_common_reference():
    single = coupled()
    uneven = LineNetwork(single.frequency, single.s, [50., 60., 50., 50.], single.port_names)
    with pytest.raises(ValueError, match='need one common reference'):
        dumps_touchstone(uneven, mixed_mode_order=ORDER)
    text = dumps_touchstone(single, mixed_mode_order=ORDER).replace('[Reference] 50 50 50 50', '[Reference] 50 60 50 50')
    with pytest.raises(ValueError, match='need one common reference'):
        read_touchstone(text, mixed_mode='single-ended')
    with pytest.raises(ValueError, match='needs version 2.0'):
        dumps_touchstone(single, version='1', mixed_mode_order=ORDER)
    with pytest.raises(ValueError, match='needs mixed_mode_order'):
        dumps_touchstone(single.mixed_mode())


def noise():
    return TouchstoneNoise([1e6, 1e9], [1.5, 2.25], [.3*np.exp(.5j), .2*np.exp(-1j)], [.4, .35])


@pytest.mark.parametrize('version', ['1', '2.0'])
def test_two_port_noise_data_is_kept_only_on_request(version):
    net = network(2)
    text = dumps_touchstone(net, version=version, noise=noise())
    if version == '2.0':
        assert '[Number of Noise Frequencies] 2' in text and '[Noise Data]' in text
    with pytest.raises(ValueError, match="noise='keep'"):
        read_touchstone(text, ports=2)
    with pytest.raises(ValueError, match="noise='keep'"):
        loads_touchstone(text, ports=2)
    data = read_touchstone(text, ports=2, noise='keep')
    np.testing.assert_array_equal(data.network.s, net.s)
    np.testing.assert_array_equal(data.noise.frequency, noise().frequency)
    np.testing.assert_array_equal(data.noise.nf_min_db, noise().nf_min_db)
    np.testing.assert_allclose(data.noise.gamma_opt, noise().gamma_opt, rtol=1e-15)
    np.testing.assert_array_equal(data.noise.rn_normalized, noise().rn_normalized)


def test_invalid_noise_is_rejected():
    text = dumps_touchstone(network(2), noise=noise())
    for old, new, message in [
            ('[Number of Noise Frequencies] 2', '[Number of Noise Frequencies] 3', 'noise frequency count'),
            ('[Noise Data]', '', 'incomplete Touchstone frequency record'),
            ('[Number of Noise Frequencies] 2\n', '', 'must follow network data and'),
    ]:
        with pytest.raises(ValueError, match=message):
            read_touchstone(text.replace(old, new), noise='keep')
    with pytest.raises(ValueError, match='two-port files only'):
        dumps_touchstone(network(3), noise=noise())
    late = TouchstoneNoise([3e9], [1.], [.1], [.2])
    with pytest.raises(ValueError, match='at or below the last network frequency'):
        dumps_touchstone(network(2), version='1', noise=late)


def test_writer_argument_checks():
    net = network(2)
    for kwargs, message in [(dict(version='3'), 'version'), (dict(frequency_unit='THz'), 'frequency_unit'),
                            (dict(data_format='XY'), 'data_format'), (dict(matrix_format='band'), 'matrix_format'),
                            (dict(two_port_order='11_22'), 'two_port_order'),
                            (dict(version='1', two_port_order='12_21'), 'always in 21_12')]:
        with pytest.raises(ValueError, match=message):
            dumps_touchstone(net, **kwargs)
    with pytest.raises(ValueError, match="mixed_mode must be"):
        read_touchstone(net.touchstone(), mixed_mode='modal')
    with pytest.raises(ValueError, match="noise must be"):
        read_touchstone(net.touchstone(), noise='drop')


def test_independent_skrf_reader_and_mixed_mode_conversion(tmp_path):
    import importlib.metadata as metadata
    import warnings
    from crosscheck import Stopwatch, emit, make_record, observable, require_tool
    skrf = require_tool('scikit-rf')
    clock = Stopwatch()
    rng = np.random.default_rng(7)
    s = .2*(rng.normal(size=(3, 4, 4)) + 1j*rng.normal(size=(3, 4, 4)))  # generic, nonreciprocal
    single = LineNetwork([1e7, 1.5e9, 3e9], s, [50.]*4, ('a', 'b', 'c', 'd'))
    errors = []
    sym = LineNetwork(single.frequency, (s + s.swapaxes(1, 2))/2, [40., 50., 60., 70.], single.port_names)
    for net, kwargs in [(single, dict(version='1', frequency_unit='GHz')), (single, dict(data_format='MA')),
                        (sym, dict(matrix_format='lower', frequency_unit='MHz')),
                        (sym, dict(matrix_format='upper', data_format='DB'))]:
        path = tmp_path/'written.s4p'
        path.write_text(dumps_touchstone(net, **kwargs), encoding='ascii')
        with clock('reference'):
            reference = skrf.Network(str(path))
        np.testing.assert_array_equal(reference.f, net.frequency)
        np.testing.assert_array_equal(reference.z0[0].real, net.z_ref)
        errors.append(float(np.max(abs(reference.s - net.s))))
    # scikit-rf se2gmm(p=2) pairs ports (1,2) and (3,4) and orders d1, d2, c1, c2.
    with clock('openphysics'):
        text = dumps_touchstone(single, mixed_mode_order=ORDER)
        ours = read_touchstone(text, mixed_mode='mixed-mode').network
        back = read_touchstone(text, mixed_mode='single-ended').network
    with clock('reference'):
        reference = skrf.Network(frequency=skrf.Frequency.from_f(single.frequency, unit='hz'), s=single.s, z0=50)
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            reference.se2gmm(p=2)
    np.testing.assert_array_equal(reference.z0[0].real, ours.z_ref)
    errors += [float(np.max(abs(reference.s - ours.s))), float(np.max(abs(back.s - single.s)))]
    maximum = max(errors)
    assert maximum < 1e-14
    record = make_record(case='sipi-touchstone2-output', physics='network sample interchange',
        api='sipi.touchstone.dumps_touchstone/read_touchstone', discretization='strict Touchstone 1/2.0 text',
        tool='scikit-rf', tool_discretization='independent Touchstone reader and se2gmm',
        matched=['written v1/v2, RI/MA/DB, Hz/MHz/GHz, full/lower/upper, per-port references',
                 'mixed-mode order D1,2 D3,4 C1,2 C3,4 against se2gmm(p=2) of the same generic S'],
        not_matched=['format agreement is not measurement calibration or field accuracy'],
        observables=[observable('S matrix', '1', 'maximum absolute difference', maximum, 1e-14)],
        analytical_acceptance='tests/sipi/test_touchstone2.py: synthetic matrices and exact round trips',
        stopwatch=clock)
    record['openphysics']['distribution'] = 'sipi'
    record['openphysics']['version'] = metadata.version('sipi')
    emit(record)
