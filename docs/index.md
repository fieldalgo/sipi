# SIPI documentation

[한국어](index.ko.md)

SIPI analyzes signal and power integrity in PCB interconnects. Start with a
cross-section, extract transmission-line parameters, and use explicit material,
conductor and termination models to study a channel. Python, saved JSON inputs
and the local workbench share the calculation engine.

## Choose a starting point

| You want to… | Start here |
| --- | --- |
| Install SIPI and calculate a first line | [Getting started](getting-started.md) |
| Follow a worked example | [18 tutorials](packages/sipi/tutorials/README.md): microstrip, differential pairs, loss, channels and eyes |
| Find the steps for an engineering task | [User guide](guide.md) |
| Look up an input, result or model contract | [Reference](reference.md), [public API](packages/sipi/api.md) and [JSON schemas](packages/sipi/json_schemas.md) |
| Understand what an accuracy result means | [Reading accuracy](packages/sipi/tutorials/06-reading-accuracy.md) and [optional accuracy estimates](packages/sipi/accuracy.md) |

```{toctree}
:hidden:
:maxdepth: 2
:caption: Use SIPI

getting-started
guide
reference
```

## Read results with their model

Lengths are in metres and results use SI units unless a page states otherwise.
A quasi-static cross-section calculation is not a general three-dimensional
full-wave interconnect model. Mesh refinement, outer boundaries and the
assumptions of each material or conductor model affect the result. The
[accuracy tutorial](packages/sipi/tutorials/06-reading-accuracy.md) explains
which checks to make before using a number in a design.

This documentation describes the development source. Install the matching
engine dependencies described in the [first tutorial](packages/sipi/tutorials/01-first-microstrip.md);
a package version alone does not identify an unreleased build. Experimental
features, including the low-level eye and power-plane-pair APIs, state their
limits on their reference pages. See [release readiness](release.md) for the
status of package, browser and executable distribution.

## Develop and verify

[Build or contribute to these docs](documentation.md), read the
[product architecture](architecture.md), or follow the
[development and validation workflow](development.md). The
[release checklist](release.md), [extraction validation record](migration-validation.md)
and [third-party notices](third-party.md) explain distribution and provenance.

```{toctree}
:hidden:
:maxdepth: 1
:caption: Development

documentation
architecture
development
release
migration-validation
third-party
```
