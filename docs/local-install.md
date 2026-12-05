# Local installation and Python

[한국어](local-install.ko.md)

Use Git and Python 3.12 or newer to run saved inputs from the command line or use the Python examples. For the hosted calculator, follow [your first calculation](getting-started.md).

## Install the development build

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
assets. `pip check` should report **No broken requirements found**. This development
checkout uses the planned product version **0.0.2**. Record `git -C sipi rev-parse HEAD`
as well when sharing results, because a version string alone does not identify a build.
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
