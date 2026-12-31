"""Write the multilayer guide's stack (docs/packages/sipi/plane_stack.md) as a sipi.ir-drop/2 file.

python workbench/tests/irdrop_stack_case.py OUT.json [--own-return]   (used by irdrop-stack-browser.mjs)

--own-return gives the cpu a return contact of its own on the ground layer (20, 4) mm, r 2 mm.
"""
import sys

from sipi.ir_drop_document import IRDropStackDocument


def rect(x0, y0, x1, y1):
    return dict(polygon=[[x0, y0], [x1, y0], [x1, y1], [x0, y1]])


def disc(x, y, r):
    return dict(circle=dict(center=[x, y], radius_m=r, segments=32))


def document(own_return=False):
    board = rect(0, 0, .06, .04)
    layer = lambda name, z, holes=(): dict(name=name, outline=board, holes=list(holes), thickness_m=35e-6,  # noqa: E731
                                           conductivity_s_per_m=5.8e7, z_m=z)
    return IRDropStackDocument(
        [layer('top', 0.0, [rect(.025, .01, .032, .032)]), layer('inner', 2e-4), layer('gnd', 4e-4)],
        [dict(name='vrm', layer='top', contact=disc(.006, .006, .002), voltage_v=1.0),
         dict(name='vrm_gnd', layer='gnd', contact=disc(.006, .012, .002), voltage_v=0.0)],
        [dict(name='cpu', current_a=10.0, supply=dict(layer='inner', contact=disc(.048, .026, .003)),
              **{'return': dict(layer='gnd', contact=disc(.02, .004, .002) if own_return else disc(.048, .026, .003))}),
         dict(name='mem', current_a=3.0, supply=dict(layer='top', contact=disc(.05, .008, .0015)), **{'return': None})],
        [dict(name=f'v{k}', contact=disc(x, y, 1.5e-4), layers=['top', 'inner'],
              barrel=dict(drill_m=3e-4, plating_m=25e-6, conductivity_s_per_m=5.8e7), resistances_ohms=None)
         for k, (x, y) in enumerate([(.040, .020), (.044, .020), (.040, .032), (.044, .032)])],
        output=dict(field=True))


if __name__ == '__main__':
    # newline='\n': the panel saves LF, and Windows would otherwise write CRLF.
    with open(sys.argv[1], 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(document('--own-return' in sys.argv).dumps())
