# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""A line + via + line channel and a differential pair channel as saved assemblies."""
import numpy as np

from sipi import (CrossSectionDocument, DifferentialVia, DifferentialViaDocument, GroundViaRing,
                  NetworkAssemblyDocument, Via, ViaDielectric, ViaDocument, ViaMetal)
from sipi.default_line import DefaultPanelTransmissionLineDocument
from sipi.templates import coupled_microstrip, microstrip

mm = 1e-3
frequency = [0., 5e8, 1e9, 2e9]          # every component uses the same samples
mesh = dict(edge_size=10e-6, far_size=.2e-3, grade=.1)


def line(section, length):
    doc = DefaultPanelTransmissionLineDocument(CrossSectionDocument(section, mesh=mesh), frequency,
                                               materials={}, conductor={'kind': 'perfect'}, length=length,
                                               current_method='volume-p1')
    return {'kind': 'transmission-line', 'document': doc.to_dict()}


stackup = dict(
    metals=[ViaMetal('L1', 'signal'), ViaMetal('L2', 'plane'), ViaMetal('L3', 'plane'), ViaMetal('L4', 'signal')],
    dielectrics=[ViaDielectric(.2*mm, 4.3), ViaDielectric(1.*mm, 4.5), ViaDielectric(.2*mm, 4.3)],
    antipads={'L2': .8*mm, 'L3': .8*mm}, entry='L1', exit='L4')

# Single-ended: 10 mm microstrip, a through via, 20 mm microstrip.
via = Via(drill_diameter=.3*mm, pads={'L1': .6*mm, 'L4': .6*mm},
          ground_vias=GroundViaRing(4, 1.*mm, .3*mm), **stackup)
trace = microstrip(width=.3e-3, substrate_height=.2e-3, eps_r=4.)
channel = NetworkAssemblyDocument(line(trace, .01), schema='sipi.network-assembly/4', connections=[
    dict(network={'kind': 'via', 'document': ViaDocument(via, frequency).to_dict()},
         ports=[['far:signal', 'entry']]),
    dict(network=line(trace, .02), ports=[['exit', 'near:signal']]),
])
saved = channel.dumps()                  # the caller may write this text to a file
result = NetworkAssemblyDocument.loads(saved).analyze()
s = result.network.s
print('ports', result.network.port_names, 'via f_max', result.extractions[1].f_max)
for f, s11, s21 in zip(result.network.frequency, s[:, 0, 0], s[:, 1, 0]):
    print(f'{f/1e9:4.1f} GHz  |S11| {abs(s11):.4f}  |S21| {abs(s21):.4f}')

# Differential: coupled microstrip, a differential via, coupled microstrip.
pair = DifferentialVia(drill_diameter=.25*mm, pads={'L1': .45*mm, 'L4': .45*mm},
                       ground_vias=GroundViaRing(6, 1.4*mm, .25*mm), pitch=1.*mm,
                       **dict(stackup, antipads={'L2': .7*mm, 'L3': .7*mm}))
coupled = coupled_microstrip(width=.2e-3, gap=.2e-3, substrate_height=.2e-3, eps_r=4.)
differential = NetworkAssemblyDocument(line(coupled, .01), schema='sipi.network-assembly/4', connections=[
    dict(network={'kind': 'via', 'document': DifferentialViaDocument(pair, frequency).to_dict()},
         ports=[['far:positive', 'entry_p'], ['far:negative', 'entry_n']]),
    dict(network=line(coupled, .02), ports=[['exit_p', 'near:positive'], ['exit_n', 'near:negative']]),
])
mixed = differential.analyze().network.mixed_mode()     # d_near, d_far, c_near, c_far
for f, sdd21, scd21 in zip(mixed.frequency, mixed.s[:, 1, 0], mixed.s[:, 3, 0]):
    print(f'{f/1e9:4.1f} GHz  |Sdd21| {abs(sdd21):.4f}  |Scd21| {abs(scd21):.2e}')
print('max |Scd21| comes from the coupled-line meshes; the symmetric via adds none:',
      np.max(abs(mixed.s[:, 3, 0])))
