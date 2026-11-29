# 1. Install and compute a first microstrip

[한국어](../../../locales/ko/pages/packages/sipi/tutorials/01-first-microstrip.md)

[Tutorials](README.md) · Next: [2. Differential pair](02-differential-pair.md)

## Install

SIPI uses two engine packages, galerkin (finite elements) and meshine (meshing),
built from the commit recorded in `dependencies.json`. They are not yet on PyPI,
so install them from that commit, then install SIPI without dependency
resolution:

```sh
git clone https://github.com/fieldalgo/openphysics
git -C openphysics checkout <commit from sipi/dependencies.json>
python -m pip install ./openphysics/packages/meshine ./openphysics/packages/galerkin
python -m pip install numpy scipy shapely
python -m pip install --no-deps ./sipi
python -m sipi --version
```

[Development](../../../development.md) explains why the exact commit matters and
how to verify an installed build.

## A first microstrip

A template builds a complete cross-section from a few board dimensions. This is
a 0.35 mm trace of 35 µm copper on 0.2 mm of FR-4-like dielectric (εr 4.3) over
a ground plane:

```python
from sipi import microstrip

section = microstrip(width=0.35e-3, substrate_height=0.2e-3, eps_r=4.3,
                     thickness=35e-6)
line = section.analyze()
print(f"Z0 = {line.z0:.2f} ohm, eps_eff = {line.eps_eff:.3f}, "
      f"delay = {line.delay * 1e9:.3f} ns/m")
print("C =", line.C, "F/m;  L =", line.L, "H/m")
assert 49 < line.z0 < 52
```

It prints Z0 ≈ 50.7 Ω and εeff ≈ 3.13. `analyze()` meshes the section, solves
the electrostatic field once with the dielectric and once in vacuum, and
returns per-metre matrices; `z0`, `eps_eff` and `delay` are for a single
signal conductor.

## What the template built

The section is an ordinary `CrossSection`: layers stacked from the bottom
ground, traces with their position, and a finite box around them.

```python
print([(layer.name, layer.thickness, layer.eps_r) for layer in section.layers])
print("box", section.width, "m wide,", section.height, "m high;",
      "walls:", section.bottom, section.top, section.sides)
print("mesh:", section.mesh_settings())
```

The field is solved inside that box, so its size matters. Since 2026-11-28 a
microstrip template uses a box 80 substrate heights wide with 40 heights of air
(box rule `v2`); the walls are open (insulating). Tutorial 6 shows how much the
box and the mesh change the answer and how to check them. The full list of
templates and their parameters is in [templates and design](../design.md).

## Your own stackup

Templates are shortcuts. For any other stackup, list the layers and traces
yourself:

```python
from sipi import CrossSection, Layer, Trace

custom = CrossSection(
    layers=[Layer("core", 0.2e-3, eps_r=4.3), Layer("air", 4e-3)],
    traces=[Trace("sig", x=0.0, width=0.35e-3, y=0.2e-3, thickness=35e-6)],
    width=8e-3)
print(f"Z0 = {custom.analyze().z0:.2f} ohm")
```

This box (8 mm × 4.2 mm) is smaller than the template's, so Z0 comes out about
0.1 Ω higher; see tutorial 6. [Overview](../overview.md) describes
`CrossSection`, `Layer` and `Trace` in full, including tapered and polygonal
traces and local dielectric regions.
