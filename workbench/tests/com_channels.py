"""Channels and documents for the COM estimate browser check (com-browser.mjs).

The three-pair coupled RLGC of sipi-lab notes/com-extension-2026-12-27 (make_xtalk.py; the
same L, C, R and G) on COUNT frequencies from 50 MHz in equal whole-Hz steps (up to 40 GHz),
victim pair B between A and C, written as 4-port Touchstone v1 files with ports in the order
input p, input n, output p, output n:
  thru (B near -> B far), fext_a and fext_c (A or C near -> B far), next_a (A far -> B far).

    python com_channels.py channels DIR LENGTH_M COUNT
    python com_channels.py largest DIR      # the largest allowed document (8 aggressors) -> DIR/largest.json,
                                            # and one frequency more (above 8 MiB) -> DIR/over.json
"""
import json
import sys

import numpy as np

from sipi import rlgc_network
from sipi.com_document import ComEstimateDocument, default_parameters, default_package
from sipi.network import LineNetwork
from sipi.touchstone import dumps_touchstone

PORTS = ['p1', 'p2', 'p3', 'p4']
LIMIT_BYTES = 8*1024*1024


def channels(length, count):
    # Whole-Hz steps from 50 MHz, so the grid is exactly uniform (ICN needs it): 1001 points are 39.95 MHz apart.
    f = 5e7 + np.arange(count)*np.floor(3.995e10/(count-1))
    n = 6
    def k(i, j, own, inner, cross):
        return own if i == j else inner if i//2 == j//2 else cross[abs(i-j)]
    lx = {1: 8e-9, 2: 2.4e-9, 3: .8e-9, 4: .3e-9, 5: .12e-9}
    cx = {1: -3.2e-12, 2: -1e-12, 3: -.3e-12, 4: -.12e-12, 5: -.04e-12}
    L = np.array([[k(i, j, 300e-9, 30e-9, lx) for j in range(n)] for i in range(n)])
    C = np.array([[k(i, j, 120e-12, -10e-12, cx) for j in range(n)] for i in range(n)])
    r = np.hypot(5., 1.72e-3*np.sqrt(f))
    pair = np.kron(np.eye(3), np.array([[1., .1], [.1, 1.]]))
    net = rlgc_network(f, R=np.array([pair*x for x in r]), L=L, C=C, G=np.array([2*np.pi*x*.015*C for x in f]),
                       length=length, names=['ap', 'an', 'bp', 'bn', 'cp', 'cn'])
    def four(idx):
        return dumps_touchstone(LineNetwork(f, net.s[:, idx][:, :, idx], np.full(4, 50.), PORTS),
                                version='1', frequency_unit='Hz')
    return {'thru': four([2, 3, 8, 9]), 'fext_a': four([0, 1, 8, 9]), 'fext_c': four([4, 5, 8, 9]),
            'next_a': four([6, 7, 8, 9])}


def largest_document(count):
    files = channels(.3, count)
    network = lambda name: dict(kind='touchstone', text=files[name], ports=4, port_names=PORTS)
    pairs = dict(tx=PORTS[:2], rx=PORTS[2:])
    cycle = ['fext_a', 'fext_c', 'next_a']
    parameters = {**default_parameters(), 'window_ui': 8192, 'samples_per_ui': 32, 'tx_main_min': .01,
                  'ctle_dc_gains_db': [float(x) for x in np.linspace(-15, 0, 16)],
                  'tx_pre_values': [float(x) for x in np.linspace(-.15, 0, 16)],
                  'tx_post_values': [float(x) for x in np.linspace(-.3, 0, 16)]}
    return ComEstimateDocument(dict(network=network('thru'), pairs=pairs), parameters=parameters,
                               package=default_package(), max_seconds=3600.,
                               fext=[dict(name=f'FEXT {k+1}', network=network(cycle[k % 3]), pairs=pairs) for k in range(4)],
                               next=[dict(name=f'NEXT {k+1}', network=network(cycle[(k+4) % 3]), pairs=pairs) for k in range(4)])


def largest(out):
    """The largest frequency count whose nine-network document is at most 8 MiB (bisection)."""
    low, high = 2, 4000
    size = lambda count: len((largest_document(count).dumps()+'\n').encode('utf-8'))
    while high-low > 1:
        mid = (low+high)//2
        low, high = (mid, high) if size(mid) <= LIMIT_BYTES else (low, mid)
    text = largest_document(low).dumps()+'\n'
    with open(f'{out}/largest.json', 'w', encoding='utf-8') as fh:
        fh.write(text)
    over = largest_document(low+1).dumps()+'\n'
    with open(f'{out}/over.json', 'w', encoding='utf-8') as fh:
        fh.write(over)
    print(json.dumps(dict(frequencies=low, bytes=len(text.encode('utf-8')), over_bytes=len(over.encode('utf-8')))))


if __name__ == '__main__':
    if sys.argv[1] == 'channels':
        for name, text in channels(float(sys.argv[3]), int(sys.argv[4])).items():
            with open(f'{sys.argv[2]}/{name}.s4p', 'w', encoding='utf-8') as fh:
                fh.write(text)
    else:
        largest(sys.argv[2])
