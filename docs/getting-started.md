# Getting started

[한국어](getting-started.ko.md)

Start here if you have a PCB cross-section and want to calculate its impedance,
or if you want to run SIPI's Python examples. The first exercise needs no measured
data: you will calculate a microstrip, widen its trace, and compare the result.
You need a computer, Git, and Python 3.12 or newer. Python 3.12 is the version used
to verify these instructions.

## Install the development build

The public website introduces SIPI and hosts this handbook. The instructions below
install a local calculation engine and browser workbench. A Python wheel is an
installable package, not an application that bundles Python. Published package
compatibility and the installation-free desktop distribution are tracked in
[release readiness](release.md).

Open a terminal and create a folder for the two source repositories:

```sh
mkdir sipi-work
cd sipi-work
git clone https://github.com/fieldalgo/sipi
git clone https://github.com/fieldalgo/openphysics
```

Create an isolated environment. On Linux or macOS:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell, use these two commands instead:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

Run the remaining commands from `sipi-work`, with that environment active. Read
the engine commit from this SIPI checkout so the two projects match; do not replace
it with the latest OpenPhysics branch.

```sh
python -c "import json, subprocess; pin=json.load(open('sipi/dependencies.json'))['development_source']['commit']; subprocess.run(['git', '-C', 'openphysics', 'checkout', '--detach', pin], check=True)"
python -m pip install ./openphysics/packages/meshine ./openphysics/packages/galerkin "shapely>=2.0.2"
python -m pip install --no-deps ./sipi
python -m pip check
python -m sipi --version
python -c "from sipi import microstrip; print('SIPI import OK')"
```

The first install command installs `meshine` (meshing), `galerkin` (finite elements),
and their dependencies; the next builds and installs SIPI, including its workbench
assets. `pip check` should report **No broken requirements found**. Version 0.1.0
is the current development version; record `git -C sipi rev-parse HEAD` as well
when sharing results, because a version string alone does not identify a build.
An internet connection is needed for cloning and the initial package installation.
Keep the environment active when following the examples.

If `python -m sipi` cannot import SIPI, check that this is the environment where
you installed it. If `galerkin` or `meshine` is missing, rerun the dependency
installation above. See [development](development.md) for installed-artifact
validation and dependency details.

## Choose how to run a calculation

| Interface | First action | Use it for |
| --- | --- | --- |
| Local workbench | Run `python -m sipi gui --no-browser --port 0`; follow the [launch instructions](packages/sipi/local_ui.md) | Edit dimensions, inspect a diagram, save an editable design |
| Python | Save and run the [first microstrip script](packages/sipi/tutorials/01-first-microstrip.md#a-first-microstrip) | Inspect arrays and automate comparisons |
| Saved inputs and command line | Follow [saved inputs and receipts](packages/sipi/tutorials/05-saved-inputs-and-receipts.md) after the first calculation | Rerun a recorded input without a browser |

The workbench and Python use the same installed engine. After installation, the
workbench does not require a source checkout. Browser interaction has been verified
with an installed Linux build; Windows/macOS default-browser launch remains a
separate acceptance check.

## First steps

Open [1. What is the characteristic impedance of this trace?](packages/sipi/tutorials/01-first-microstrip.md).
It provides the labeled geometry, exact input values, both interfaces, and a
change-width experiment. Your checkpoint is approximately **50.66 Ω at 0.35 mm**
and **41.11 Ω at 0.50 mm**, with the other inputs unchanged.

Then check [mesh and box sensitivity](packages/sipi/tutorials/06-reading-accuracy.md)
before using a result for a design decision. The [tutorial index](packages/sipi/tutorials/README.md)
contains the complete sequence; the [task guide](guide.md) helps you choose a workflow.

## Loss and channels

An impedance calculation describes a cross-section. For attenuation and a finite
channel, continue with [materials and loss](packages/sipi/tutorials/03-materials-and-loss.md)
and [line S-parameters](packages/sipi/tutorials/07-line-s-parameters.md). Those
calculations also need frequency, line length, and reference impedances.

## Eyes and signal quality

For an experimental eye-analysis workflow, begin with a
[channel pulse response](packages/sipi/tutorials/12-channel-pulse-response.md), then
[save and rerun an eye document](packages/sipi/tutorials/16-saved-eye-documents.md).
An eye opening or BER estimate needs the stated channel, signal, and receiver
assumptions. See the [reference catalog](reference.md) for inputs and model limits.
