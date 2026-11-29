"""Display data for Touchstone files and engine networks (no new quantities)."""
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop'))
from engine import execute  # noqa: E402
from sipi.network import LineNetwork  # noqa: E402
from sipi.touchstone import loads_touchstone  # noqa: E402

rng = np.random.default_rng(3)
F = [1e9, 2e9, 3e9]
S4 = (rng.normal(size=(3, 4, 4)) + 1j*rng.normal(size=(3, 4, 4))) * .2
NAMES = ['a', 'b', 'c', 'd']
TWO_PORT = '! test\n# GHz S RI R 50\n1 0.1 0 0.9 0 0.9 0 0.1 0\n2 0.2 0.1 0.8 -0.1 0.8 -0.1 0.2 0.1\n'


def source(net):
    return {'network': dict(frequency_hz=list(net.frequency), port_names=list(net.port_names),
                            reference_ohms=list(net.z_ref), s=dict(real=net.s.real.tolist(), imag=net.s.imag.tolist()))}


def test_touchstone_source_shows_the_parsed_network_and_exports_it():
    out = execute(dict(action='network-view', source={'touchstone': dict(text=TWO_PORT, ports=2, port_names=['in', 'out'])}))
    net = loads_touchstone(TWO_PORT, ports=2, port_names=['in', 'out'])
    view = out['network']
    assert view['port_names'] == ['in', 'out'] and view['frequency_hz'] == [1e9, 2e9]
    assert np.allclose(np.array(view['real']) + 1j*np.array(view['imag']), net.s, rtol=0, atol=0)
    assert np.allclose(view['db'], 20*np.log10(np.abs(net.s)))
    assert np.allclose(view['phase_deg'], np.angle(net.s, deg=True))
    assert out['touchstone'] == net.touchstone() and out['extension'] == 's2p'
    assert 'mixed' not in out and out['renormalized_to'] is None


def test_mixed_mode_and_crosstalk_follow_the_explicit_port_order():
    net = LineNetwork(F, S4, 50, tuple(NAMES))
    mapping = ['c', 'a', 'd', 'b']
    out = execute(dict(action='network-view', source=source(net), port_map=mapping))
    order = [NAMES.index(m) for m in mapping]
    expected = LineNetwork(F, S4[:, order][:, :, order], 50, tuple(mapping)).mixed_mode()
    mixed = out['mixed']
    assert mixed['port_names'] == ['d_near', 'd_far', 'c_near', 'c_far'] and mixed['basis'] == 'mixed-mode'
    assert np.array_equal(np.array(mixed['real']) + 1j*np.array(mixed['imag']), expected.s)
    assert mixed['reference_ohms'] == [100.0, 100.0, 25.0, 25.0]
    assert np.allclose(out['crosstalk']['next_db'], 20*np.log10(np.abs(S4[:, order[1], order[0]])))
    assert np.allclose(out['crosstalk']['fext_db'], 20*np.log10(np.abs(S4[:, order[3], order[0]])))
    assert out['crosstalk']['next_ports'] == ['a', 'c'] and out['crosstalk']['fext_ports'] == ['b', 'c']


def test_reference_change_only_when_asked():
    net = LineNetwork(F, S4, [50, 50, 40, 40], tuple(NAMES))
    plain = execute(dict(action='network-view', source=source(net)))
    assert plain['network']['reference_ohms'] == [50, 50, 40, 40]
    with pytest.raises(ValueError, match='four equal-reference'):
        execute(dict(action='network-view', source=source(net), port_map=NAMES))
    changed = execute(dict(action='network-view', source=source(net), renormalize_to=50, port_map=NAMES))
    expected = net.renormalized(50.)
    assert np.allclose(np.array(changed['network']['real']) + 1j*np.array(changed['network']['imag']), expected.s, rtol=0, atol=1e-15)
    assert changed['renormalized_to'] == 50 and changed['touchstone'] == expected.touchstone()


@pytest.mark.parametrize('request_', [
    dict(action='network-view'),
    dict(action='network-view', source={}),
    dict(action='network-view', source={'touchstone': dict(text=TWO_PORT, ports=2)}),
    dict(action='network-view', source={'touchstone': dict(text=TWO_PORT, ports=3, port_names=['a', 'b'])}),
    dict(action='network-view', source={'touchstone': dict(text=TWO_PORT, ports=2, port_names=['a', 'b'])}, port_map=['a', 'b']),
    dict(action='network-view', source={'touchstone': dict(text=TWO_PORT, ports=2, port_names=['a', 'b'])}, renormalize_to=0),
    dict(action='network-view', source={'touchstone': dict(text=TWO_PORT, ports=2, port_names=['a', 'b'])}, extra=1),
    dict(action='network-view', source={'touchstone': dict(text=TWO_PORT.replace('0.9 0', 'nan 0', 1), ports=2, port_names=['a', 'b'])}),
], ids=['no-source', 'empty-source', 'no-names', 'count', 'short-map', 'zero-reference', 'extra', 'nonfinite'])
def test_refusals(request_):
    with pytest.raises(ValueError):
        execute(request_)
