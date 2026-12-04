# Getting started

[한국어](getting-started.ko.md)

Begin with the [first microstrip tutorial](packages/sipi/tutorials/01-first-microstrip.md).
It explains installation from the development source, the matching engine
dependencies and a complete first calculation. Follow its installation steps
before running the remaining examples.

## Choose how to run a calculation

| Interface | When to use it | Instructions |
| --- | --- | --- |
| Python | Build a model, inspect arrays or automate a study | [First microstrip](packages/sipi/tutorials/01-first-microstrip.md) |
| Local workbench | Edit inputs in a browser using an installed development wheel | [Local workbench](packages/sipi/local_ui.md) |
| Saved inputs and command line | Reproduce a calculation and retain its input and receipt | [Saved-input tutorial](packages/sipi/tutorials/05-saved-inputs-and-receipts.md), [CLI reference](packages/sipi/cli.md) |
| CSV tables | Convert stackups to saved inputs and results to tables | [Stackup and result exchange](packages/sipi/table_exchange.md) |

The local workbench requires its installed Python engine; it does not establish
availability of a publicly hosted calculator or a standalone executable.
[Release readiness](release.md) tracks those distribution paths separately.

## First steps

Tutorials 1–6 introduce the model, units, bounded design searches and numerical
checks. Every runnable Python block belongs to the existing documentation
example suite.

```{toctree}
:maxdepth: 1

packages/sipi/tutorials/README
packages/sipi/tutorials/01-first-microstrip
packages/sipi/tutorials/02-differential-pair
packages/sipi/tutorials/03-materials-and-loss
packages/sipi/tutorials/04-tolerance-and-yield
packages/sipi/tutorials/05-saved-inputs-and-receipts
packages/sipi/tutorials/06-reading-accuracy
```

## Loss and channels

Continue from the material and line model in tutorial 3. Specify reference
impedances, port ordering, source and load conditions when comparing networks.

```{toctree}
:maxdepth: 1

packages/sipi/tutorials/07-line-s-parameters
packages/sipi/tutorials/08-touchstone
packages/sipi/tutorials/09-mixed-mode-and-crosstalk
packages/sipi/tutorials/10-cascading-a-channel
packages/sipi/tutorials/11-periodic-response
```

## Eyes and signal quality

Tutorials 12–18 use experimental eye-analysis functions. The saved
[`sipi.eye/1` document](packages/sipi/eye_document.md) is the supported route for
keeping their inputs and results. Read the diagnostics and model limits before
interpreting a BER or eye opening.

```{toctree}
:maxdepth: 1

packages/sipi/tutorials/12-channel-pulse-response
packages/sipi/tutorials/13-bit-and-statistical-eyes
packages/sipi/tutorials/14-equalization
packages/sipi/tutorials/15-crosstalk-aggressors
packages/sipi/tutorials/16-saved-eye-documents
packages/sipi/tutorials/17-pam4
packages/sipi/tutorials/18-materials-and-the-eye
```

Next, use the [task guide](guide.md) to find a workflow or the
[reference catalog](reference.md) for detailed inputs, units and limitations.
