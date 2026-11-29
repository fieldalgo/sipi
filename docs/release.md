# Release readiness and checklist

[한국어](release.ko.md)

SIPI has three release paths that share one engine and one set of JSON documents:
the `sipi` distribution on PyPI (Python package and `sipi` command), the static
browser bundle intended for `sipi.fieldalgo.com`, and the installation-free Windows
x64 executable. None of them has been released. This page records what is ready,
what remains, and the steps a maintainer follows. Nothing in this repository
publishes a package, creates a tag or release, deploys a site or changes DNS on its
own; every such step below is a manual maintainer action.

## Readiness

Status as of the branch that added this page (main `8f08849`, engine pin openphysics
`96aad05f`). **Done**: in place and checked. **Fixable now**: can be changed in this
repository without publishing anything. **External**: needs a maintainer decision,
an account or a third party.

### PyPI distribution `sipi`

| Item | Status | Notes |
| --- | --- | --- |
| Project name | Done | `sipi`, `galerkin` and `meshine` are reserved on PyPI by FieldAlgo with 0.0.1 placeholders. The current requirement `>=0.0.2` excludes those placeholders. |
| Metadata | Done | PEP 639 `License-Expression: Apache-2.0`, `License-File` LICENSE and NOTICE, `Requires-Python >=3.12`, classifiers, `sipi` entry point, keywords, Documentation and Changelog URLs. `twine check --strict` passes for the sdist and the wheel. |
| PyPI description | Done | README links are absolute, so they resolve on PyPI (`tools/check_release.py` refuses relative links). |
| License and NOTICE | Done | Byte-identical LICENSE and NOTICE in the wheel (`dist-info/licenses/`) and at the sdist root; the wheel's `sipi/_workbench/ui/notices.txt` carries LICENSE, NOTICE and `workbench/PYTHON_NOTICES.md`. |
| Wheel contents | Done | Pure `py3-none-any`, only `sipi/` and its `dist-info`: 309 files under `sipi/` (24 of them the local workbench), no tests and no bytecode. |
| sdist contents | Done | `src/sipi`, the workbench files the wheel copies, 5 reference-data files under `tests/sipi/reference_data`, build files, LICENSE, NOTICE, README; no `.github`, `.validation` or `.git`. |
| Installed check | Done | `tests/wheel/test_sipi_wheel.py` passes in a fresh environment outside the checkout with the wheel and engine wheels built from the pinned commit; `tools/check_installed.py` runs the full installed suite in Validate. |
| Release rules | Done | `tools/check_release.py` (tests in `tools/tests/test_check_release.py`). |
| Release workflow | Done (draft) | `.github/workflows/release.yml`: manual dispatch with an existing tag, builds, checks and uploads the artifacts for review; the publish job is disabled. |
| Wheel reproducibility | Done | Two builds with the same `SOURCE_DATE_EPOCH` gave the same wheel SHA-256. |
| sdist reproducibility | Fixable now | Two sdists of the same tree differ (archive timestamps). Record the sdist hash that is uploaded; byte-reproducible sdists are not claimed. |
| Python versions | Fixable now | Validate runs CPython 3.12 only, so only 3.12 is declared. Add a 3.13 classifier after Validate runs 3.13. |
| Engine requirement | External | The wheel still says `galerkin>=0.0.2,<0.2` and `meshine>=0.0.2,<0.2`, matching development wheels built from the pinned commit. A release needs published engine versions; see [Engine requirement](#engine-requirement). |
| Published-engine regression | External | After the engine is published, the full regression must pass against the published wheels on Linux, macOS and Windows. |
| Publishing | External | PyPI trusted publisher for `fieldalgo/sipi` and `release.yml`, a `pypi` GitHub environment with required reviewers, a reviewed commit pin of the publishing action, and the maintainer account with two-factor authentication. |
| Versions and authorship | External | First version number (currently `0.1.0`) and the author/maintainer shown on PyPI (`pyproject.toml` says Yongha Kim; the reserved placeholder says FieldAlgo). What happens to the 0.0.1 placeholder (keep or yank). |

### Static browser bundle

| Item | Status | Notes |
| --- | --- | --- |
| Staging | Done | `workbench/packaging/browser.py` stages the UI, Pyodide 0.29.5 (archive SHA-256), numpy/scipy/shapely from the Pyodide lock (lock SHA-256 each), and pure galerkin/meshine/sipi wheels built from clean checkouts at the exact pins. A run at the current `engine-ref.txt` gave 36 files, 34.3 MB; the largest file is the 16.4 MB SciPy wheel. |
| Download integrity | Done | Every download is now hash-pinned: the Pyodide and CPython license texts and the array-api-compat wheel were previously taken unpinned (the last from the live PyPI index). |
| Runtime integrity | Done | The Worker checks the size and SHA-256 of every file in `runtime-manifest.json` before loading it. |
| Notices | Done | Upstream notices from every wheel plus reviewed supplemental notices (`workbench/packaging/notices/manifest.json`, hash-checked). |
| Engine reference | Fixable now | `workbench/packaging/engine-ref.txt` pins sipi `bcff695`, older than main. For a release it must name the release commit, whose `dependencies.json` then selects the engine. |
| Manifest trust | Fixable now | The manifest is trusted as served from the same origin. Pinning its SHA-256 in the page, or serving it immutable next to versioned assets, would let the page detect a changed manifest. |
| CI build | Fixable now | No workflow stages the browser bundle; the node/Chromium browser checks in `workbench/README.md` run locally. |
| Release status | External | The manifest says `local validation candidate` and `redistribution_review: incomplete`. Completing the redistribution review of the Pyodide runtime (MPL-2.0) and the native libraries in its packages, including GEOS (LGPL-2.1), is a maintainer/legal decision. |
| Hosting | External | Static host, TLS and DNS for `sipi.fieldalgo.com`; `application/wasm` for `.wasm`; a per-file limit of at least 16.4 MB; cache rules (versioned paths immutable, `index.html` and the manifest revalidated); a Content-Security-Policy that allows the Worker and WebAssembly compilation; whether any analytics run. |

### Windows single executable

| Item | Status | Notes |
| --- | --- | --- |
| Build | Done | `workbench/packaging/windows.py`: Nuitka onefile with CPython 3.13.17, Visual Studio 2022, build tools pinned in `requirements-windows.txt`, first-party wheels audited byte for byte before freezing, inventory and compilation report kept. |
| Smoke | Done | `workbench/packaging/smoke.py` measures startup, a calculation, oversized-request rejection, exit and cleanup of the actual executable. |
| CI | Done | `workbench-candidate.yml` builds and smokes on `windows-2022` and uploads reports only (no executable). It now also has a manual dispatch, so main can be checked. |
| Version resource | Done | The file and product version come from the frozen sipi wheel (`0.1.0` becomes `0.1.0.0`) instead of a fixed string. |
| Notices | Done | CPython, Nuitka's zstd, runtime wheel notices and supplemental notices go into `ui/notices.txt` inside the executable. |
| Reproducibility | Fixable now | Two builds have not been compared. Record the executable hash of the build that is signed; byte-reproducible executables are not claimed. |
| Engine reference | Fixable now | Same `engine-ref.txt` as the browser bundle. |
| Code signing | External | Authenticode certificate (organization validation or extended validation), where the key lives (hardware token or signing service), the timestamp server, and SmartScreen reputation. |
| Distribution | External | Where the executable is downloaded from (GitHub Releases or the website), the supported Windows versions, and the redistribution review of the bundled native files (OpenBLAS, the Microsoft C runtime and others listed in `inventory.json`). |

## Versions and the changelog

- One SIPI version per release, shared by the PyPI distribution, the browser bundle
  and the executable. `pyproject.toml` and `sipi.__version__` must be equal
  (checked by `tools/check_release.py` and the installed wheel test).
- Versions follow PEP 440 `MAJOR.MINOR.PATCH`, with `aN`, `bN` or `rcN` for
  pre-releases. While the major version is 0, a release with a changed default,
  a removed public name or a refused saved document raises MINOR; other releases
  raise PATCH.
- Saved JSON schema versions (for example `sipi.template-section/2`) are independent
  of the package version and change only with the document contract.
- Between releases the version stays at the next planned release. Development
  builds are identified by commit and wheel SHA-256, not by version.
- New CHANGELOG entries go at the top, under `## Unreleased`, in English and Korean.
  At a release, the maintainer renames that heading to `## X.Y.Z - YYYY-MM-DD` and
  starts a new empty `## Unreleased` above it. `tools/check_release.py --release`
  requires the `## X.Y.Z` heading.
- A release tag is an annotated `vX.Y.Z` on a main commit whose Validate run passed.
  Only a maintainer creates it; no workflow creates tags.

## Engine requirement

During development `dependencies.json` names the openphysics commit the CI builds
galerkin and meshine from, and `published_release_compatibility` is the string
`"not yet verified"`. A release instead depends on published engine versions:

1. galerkin and meshine are published from a commit that contains everything the
   pinned commit provides (normally the pinned commit itself).
2. Record the verified versions in `dependencies.json`, keeping `development_source`:

   ```json
   "published_release_compatibility": {
     "galerkin": {"requirement": ">=0.1.0,<0.2", "verified": "0.1.0"},
     "meshine": {"requirement": ">=0.1.0,<0.2", "verified": "0.1.0"}
   }
   ```

3. Set the same specifiers in `pyproject.toml` (`galerkin>=0.1.0,<0.2`). The lower
   bound is the verified version; the upper bound is the next minor version, because
   0.x engine releases may change their API.
4. Run the full regression against the published wheels (`pip download
   galerkin==0.1.0 meshine==0.1.0 --no-deps`, then `tools/check_installed.py` with
   those wheels and the matching simcase wheel), on Linux, macOS and Windows.
   Compare the published wheel hashes with wheels built from the recorded commit.
5. `tools/check_release.py --release` then requires the wheel's `Requires-Dist`
   to equal the recorded requirements.

## Checklist: PyPI

1. Engine requirement complete (above).
2. Version and CHANGELOG heading set; README and docs describe what is released.
3. Locally, in a clean tree:

   ```sh
   SOURCE_DATE_EPOCH=$(git log -1 --format=%ct) python -m build --no-isolation --outdir dist .
   python tools/check_release.py --dist dist --tag vX.Y.Z --release
   python -m twine check --strict dist/*
   ```

   Install the wheel in a fresh environment, copy `tests/wheel/test_sipi_wheel.py`
   outside the checkout and run it with `PYTHONPATH` unset.
4. Validate passes on the release commit; merge it to main.
5. Maintainer creates the annotated tag `vX.Y.Z`.
6. Maintainer dispatches **Release (draft)** with the tag and reviews the uploaded
   `release-check.json`, `SHA256SUMS` and installed `pip freeze`.
7. Publishing (once enabled): approve the `pypi` environment. Until then, upload the
   reviewed artifacts manually with the maintainer account.
8. After publishing: `pip install sipi==X.Y.Z` in fresh environments on Linux,
   macOS and Windows, run the installed wheel test, and record the hashes.

## Checklist: browser bundle

1. `engine-ref.txt` names the release commit.
2. Stage with clean checkouts into a new directory:
   `python workbench/packaging/browser.py --engine ENGINE --shared SHARED --output OUT`.
3. Run the browser checks of `workbench/README.md` against `OUT`.
4. Complete the redistribution review and change the manifest status accordingly.
5. Upload `OUT` unchanged to the host chosen by the maintainers; record the
   manifest SHA-256 and `staged_bytes`.

## Checklist: Windows executable

1. `engine-ref.txt` names the release commit.
2. Dispatch **Workbench candidate** on the release commit and review its reports.
3. Build the executable on the reviewed Windows build machine with
   `workbench/packaging/windows.py`, run `smoke.py`, keep `inventory.json`.
4. Sign with the organization certificate and a timestamp; record the signed hash.
5. Publish where the maintainers decided, with `notices.txt` and the hashes.
