# Release readiness and checklist

[한국어](release.ko.md)

SIPI has three release paths that share one engine and one set of JSON documents:
the `sipi` distribution on PyPI (Python package and `sipi` command), the static
browser bundle at `sipi.fieldalgo.com`, and the installation-free Windows
x64 executable. **0.0.3 is the next planned SIPI product version** ([release preparation](#version-003-release-preparation)); this repository never published a 0.0.2, but a `sipi` 0.0.2 built elsewhere is on PyPI ([Project name](#pypi-distribution-sipi)). This page records the readiness evidence,
remaining work, and steps a maintainer follows. Package publication, tag/release
creation, calculation-app hosting and DNS changes below remain explicit maintainer
actions. The separate [documentation publication workflow](documentation.md#publication-pages-and-the-product-website)
can deploy GitHub Pages after a published release or a manual dispatch, once
validation succeeds on that exact commit. It does not publish any of these three
product distributions.

## Readiness

The technical build inventory was recorded on the branch that added this page
(main `8f08849`, engine pin openphysics `96aad05f`); current hosting is linked below.
**Done**: in place and checked. **Fixable now**: can be changed in this
repository without publishing anything. **External**: needs a maintainer decision,
an account or a third party.

### PyPI distribution `sipi`

| Item | Status | Notes |
| --- | --- | --- |
| Project name | External | `sipi`, `galerkin` and `meshine` were reserved on PyPI with 0.0.1 placeholders. On 2026-12-31 (06:45 UTC) 0.0.2 of all three was uploaded from the OpenPhysics repository (tag `v0.0.2` = openphysics `c664cda3`). That `sipi` 0.0.2 is OpenPhysics's `packages/sipi` copy, not this repository: 21 modules, no `sipi` command, `galerkin==0.0.2`. OpenPhysics requires `sipi>=0.0.2,<0.1`, so a `sipi` 0.0.3 published from this repository would also be installed by new OpenPhysics installations: two repositories now publish under one project name, and which one publishes `sipi` is a maintainer decision (checked on PyPI, 2027-01-02). |
| Metadata | Done | PEP 639 `License-Expression: Apache-2.0`, `License-File` LICENSE and NOTICE, `Requires-Python >=3.12`, classifiers, `sipi` entry point, keywords, Documentation and Changelog URLs. `twine check --strict` passes for the sdist and the wheel. |
| PyPI description | Done | README links are absolute, so they resolve on PyPI (`tools/check_release.py` refuses relative links). |
| License and NOTICE | Done | Byte-identical LICENSE and NOTICE in the wheel (`dist-info/licenses/`) and at the sdist root; the wheel's `sipi/_workbench/ui/notices.txt` carries LICENSE, NOTICE and `workbench/PYTHON_NOTICES.md`. |
| Wheel contents | Done | Pure `py3-none-any`, only `sipi/` and its `dist-info`: 383 files under `sipi/` (54 of them the local workbench; the 0.0.3 release commit), no tests and no bytecode. |
| sdist contents | Done | `src/sipi`, the workbench files the wheel copies, 5 reference-data files under `tests/sipi/reference_data`, build files, LICENSE, NOTICE, README; no `.github`, `.validation` or `.git`. |
| Installed check | Done | `tests/wheel/test_sipi_wheel.py` passes in a fresh environment outside the checkout with the wheel and engine wheels built from the pinned commit; `tools/check_installed.py` runs the full installed suite in Validate. |
| Release rules | Done | `tools/check_release.py` (tests in `tools/tests/test_check_release.py`). |
| Release workflow | Done (draft) | `.github/workflows/release.yml`: manual dispatch with an existing tag, builds, checks and uploads the artifacts for review; the publish job is disabled. |
| Wheel reproducibility | Done | Two builds with the same `SOURCE_DATE_EPOCH` gave the same wheel SHA-256. |
| sdist reproducibility | Fixable now | Two sdists of the same tree differ (archive timestamps). Record the sdist hash that is uploaded; byte-reproducible sdists are not claimed. |
| Python versions | Fixable now | Validate runs CPython 3.12 only, so only 3.12 is declared. Add a 3.13 classifier after Validate runs 3.13. |
| Engine requirement | External | The wheel says `galerkin>=0.0.2,<0.2` and `meshine>=0.0.2,<0.2`. The published galerkin and meshine 0.0.2 (2026-12-31) satisfy it, but they were built from openphysics `c664cda3`, which descends from the pin `51fa5e89` with 489 commits in `packages/galerkin` and `packages/meshine` between them. SIPI is tested against the pin only, and `dependencies.json` records no verified published versions; see [Engine requirement](#engine-requirement). |
| Published-engine regression | External | The full regression against the published galerkin and meshine 0.0.2 wheels has not been run on Linux, macOS or Windows. |
| Publishing | External | PyPI trusted publisher for `fieldalgo/sipi` and `release.yml`, a `pypi` GitHub environment with required reviewers, a reviewed commit pin of the publishing action, and the maintainer account with two-factor authentication. |
| Authorship and placeholder | External | The 0.0.2 releases of all three show Yongha Kim as author, as `pyproject.toml` does; the 0.0.1 placeholders' descriptions name FieldAlgo. What happens to the 0.0.1 placeholders (keep or yank) is open. |

### Static browser bundle

| Item | Status | Notes |
| --- | --- | --- |
| Staging | Done | `workbench/packaging/browser.py` stages the UI, Pyodide 0.29.5 (archive SHA-256), numpy/scipy/shapely from the Pyodide lock (lock SHA-256 each), and pure galerkin/meshine/sipi wheels built from clean checkouts at the exact pins. The historical bundle recorded below contained 36 files, 34.3 MB; its largest file was the 16.4 MB SciPy wheel. |
| Download integrity | Done | Every download is now hash-pinned: the Pyodide and CPython license texts and the array-api-compat wheel were previously taken unpinned (the last from the live PyPI index). |
| Runtime integrity | Done | The Worker checks the size and SHA-256 of every file in `runtime-manifest.json` before loading it. |
| Notices | Done | Upstream notices from every wheel plus reviewed supplemental notices (`workbench/packaging/notices/manifest.json`, hash-checked). |
| Engine reference | Fixable now | The default SIPI packaging commit is recorded in [engine-ref.txt](../workbench/packaging/engine-ref.txt). For a release it must name the release commit, whose `dependencies.json` selects the engine. |
| Manifest trust | Fixable now | The manifest is trusted as served from the same origin. Pinning its SHA-256 in the page, or serving it immutable next to versioned assets, would let the page detect a changed manifest. |
| CI build | Fixable now | No workflow stages the browser bundle; the node/Chromium browser checks in `workbench/README.md` run locally. |
| Release status | External | The manifest says `local validation candidate`. `redistribution_review` carries the internal review text (not a legal review) only for a bundle with the reviewed digest, and `incomplete; internal validation only` otherwise ([Version 0.0.3](#version-003-release-preparation)). The maintainers decided on 2027-01-01 to use that internal review of the Pyodide runtime (MPL-2.0) and the native libraries in its packages, including GEOS (LGPL-2.1), for the 0.0.3 browser bundle without a separate legal review; it is not a legal clearance. The facts and options are in the [redistribution review packet](#redistribution-review-packet-browser-bundle). |
| Hosting | Available | Open the [hosted calculator](https://sipi.fieldalgo.com/calculator/?lang=en#/impedance/catalog). The [build report](https://sipi.fieldalgo.com/calculator/build-report.json) identifies the deployed app, engine commit and Pyodide runtime. |

### Windows single executable

| Item | Status | Notes |
| --- | --- | --- |
| Build | Done | `workbench/packaging/windows.py`: Nuitka onefile with CPython 3.13.17, Visual Studio 2022, build tools pinned in `requirements-windows.txt`, first-party wheels audited byte for byte before freezing, inventory and compilation report kept. |
| Smoke | Done | `workbench/packaging/smoke.py` measures startup, a calculation, oversized-request rejection, exit and cleanup of the actual executable. |
| CI | Done | `workbench-candidate.yml` runs two independent jobs on `windows-2022`: `tests` (the Windows adapter acceptance with the independent reference, 150-minute limit) and `build` (the executable build and smoke, 240-minute limit). Each uploads its own reports only (no executable), and the workflow has a manual dispatch. It builds the commit in `engine-ref.txt` and asserts that this commit's `dependencies.json` pins the openphysics commit of the dispatched commit. `engine-ref.txt` names the 0.0.3 release commit `524a466`, whose pin `51fa5e8` is also main's, so a dispatch on main passes this check; after a later pin change it fails until `engine-ref.txt` names a commit with the new pin. Run 53090487439, when build and tests were one 150-minute job, was cancelled at that limit during the C compile. Run 53261113572 of the split workflow (tree of main `f34cc39`, engine `524a466`, shared `51fa5e8`) passed both jobs: `tests` passed the 2,068 adapter tests with none skipped (70 minutes); `build` built `FieldAlgo-SIPI.exe` (63,064,064 bytes, file version 0.0.3.0, SHA-256 `c38675ca5743fe01f07aaa382db07e274b4dadecd2b61534766a0dc6abb71e25`) in 98 minutes, and its smoke passed in 2 minutes: startup 3.97 s; ten templates, the width goal, unequal pairs, saved analysis, 3D capacitance and recorded execution; 413 for three oversized requests; exit code 0 with no temporary files left; `--allow-native-code` refused with exit code 1 and the documented reason. The executable was not uploaded and was not kept. The smoke does not cover an isolated network or interactive desktop use; signing, the Windows redistribution review and build reproducibility remain open. |
| Version resource | Done | The file and product version come from the frozen sipi wheel instead of a fixed string: a `0.0.3` wheel gives `0.0.3.0`. |
| Notices | Done | CPython, Nuitka's zstd, runtime wheel notices and supplemental notices go into `ui/notices.txt` inside the executable. |
| Reproducibility | Fixable now | Two builds have not been compared. Record the executable hash of the build that is signed; byte-reproducible executables are not claimed. |
| Engine reference | Fixable now | Same [engine-ref.txt](../workbench/packaging/engine-ref.txt) as the browser bundle. |
| Code signing | External | Authenticode certificate (organization validation or extended validation), where the key lives (hardware token or signing service), the timestamp server, and SmartScreen reputation. |
| Distribution | External | Where the executable is downloaded from (GitHub Releases or the website), the supported Windows versions, and the redistribution review of the bundled native files (OpenBLAS, the Microsoft C runtime and others listed in `inventory.json`). |

## Redistribution review packet (browser bundle)

This section collects facts for the redistribution review of the browser bundle.
It is not legal advice and draws no legal conclusion. The maintainers decided on
2027-01-01 to use the internal review for the 0.0.3 browser bundle without a
separate legal review: `browser.py` writes its text for the reviewed digest
([Version 0.0.3](#version-003-release-preparation)), and `redistribution_review`
stays `incomplete` for any other bundle.
The decisions needed are listed in [Questions for the maintainers](#questions-for-the-maintainers).

**Measured bundle.** `workbench/packaging/browser.py` run with Pyodide 0.29.5,
`engine-ref.txt` sipi `bcff695` and its shared commit openphysics `e7526cd`.
The static site build (`workbench/packaging/static_site.py`, `THIRD-PARTY.json`)
copies the path, SHA-256, size and source of these same files from
`runtime-manifest.json`; third-party files are hash-pinned, so a static site from
the same pins carries the same bytes. License texts were read from the files
named in the table, not from package indexes.

The component versions, filenames and hashes below describe that historical bundle.

### Components

| Component | Version | Shipped as (bytes, SHA-256 prefix) | License, from | Notice | Source |
| --- | --- | --- | --- | --- | --- |
| Pyodide runtime | 0.29.5 | `runtime/pyodide.js` (18,597, `7f832a35`), `pyodide.asm.js` (1,074,322, `356c42f6`), `pyodide.asm.wasm` (8,647,684, `54309a5a`), `pyodide-lock.json` (122,027, `14d2c2db`), unmodified from the npm archive | MPL-2.0, `runtime/LICENSE-PYODIDE.txt` (Pyodide tag 0.29.5, `1f256eca`) | License text kept in `runtime/` and `notices.txt` | MPL-2.0 §3.2 asks distributors of executable form to tell recipients how to obtain the Source Code Form; upstream source is the `pyodide/pyodide` tag 0.29.5 |
| hiwire (in the runtime) | `6a1e6728` | inside `pyodide.asm.wasm` | MPL-2.0, supplemental notice | in `notices.txt` | as for Pyodide |
| CPython | 3.13.2 | inside `pyodide.asm.wasm`; standard library `runtime/python_stdlib.zip` (2,424,003, `831fd1e5`) | PSF License 2.0 and included notices, `runtime/LICENSE-PYTHON.txt` (CPython tag v3.13.2, `78b12c3a`) | license text kept | no source obligation in the PSF license |
| Libraries vendored by CPython/Emscripten | Expat, HACL\*, libmpdec, zlib 1.3.1, bzip2 1.0.6 (version string `1.0.6, 6-Sept-2010` in `pyodide.asm.wasm`), libffi, MiniLZ4, musl, libc++, libc++abi, compiler-rt, Emscripten 4.0.9 | inside the runtime files | MIT, BSD-2-Clause, Zlib, bzip2, MIT OR NCSA, Apache-2.0 WITH LLVM-exception; supplemental notices (`workbench/packaging/notices/manifest.json`, whose own status says "static closure audit incomplete") | in `notices.txt` | none of these licenses requires source distribution |
| NumPy | 2.2.5 | `runtime/numpy-2.2.5-…wasm32.whl` (2,823,762, `800c98ed`) | BSD-3-Clause, `numpy-2.2.5.dist-info/LICENSE.txt` in the wheel (1,543 bytes, main license only) | wheel license files in `notices.txt`; NumPy's `LICENSES_bundled.txt` (v2.2.5: lapack-lite BSD-3-Clause, dragon4 MIT, libdivide Zlib; Meson, spin and tempita are build tools) is not in the wheel; it is now a hash-pinned supplemental notice from the v2.2.5 tag | none |
| SciPy | 1.14.1 | `runtime/scipy-1.14.1-…wasm32.whl` (16,426,457, `7a60ad5e`) | BSD-3-Clause, `scipy-1.14.1.dist-info/LICENSE.txt` (1,536 bytes, main license only) | license files present in the wheel (for example Qhull and ARPACK copying files) reach `notices.txt`; SciPy's `LICENSES_bundled.txt` (v1.14.1: SuperLU, ARPACK, Qhull, Cephes, HiGHS, Boost BSL-1.0, ryu, L-BFGS-B, Faddeeva, qd, UNU.RAN, Biasedurn and others, all permissive) is not in the wheel; it is now a hash-pinned supplemental notice from the v1.14.1 tag, so SuperLU, Cephes, HiGHS, Boost and ryu reach `notices.txt` | none |
| OpenBLAS with LAPACK (SciPy BLAS) | 0.3.26 | separate WebAssembly side module `scipy.libs/libopenblas.so` inside the SciPy wheel | BSD-3-Clause, supplemental notices | in `notices.txt` | none |
| Fortran in SciPy | — | compiled into SciPy's extension modules; the wheel's native-file list has no separate Fortran runtime library | sources are among SciPy's bundled BSD-licensed code | as for SciPy | none |
| Shapely | 2.0.7 | `runtime/shapely-2.0.7-…wasm32.whl` (832,503, `586daa72`) | BSD-3-Clause, `shapely-2.0.7.dist-info/licenses/LICENSE.txt` | in `notices.txt` | none |
| **GEOS** | 3.12.1 (version string in both binaries) | two separate WebAssembly side modules inside the Shapely wheel: `shapely.libs/libgeos.so` (2,318,973 bytes, `7fc37b3a`) and `shapely.libs/libgeos_c.so` (199,145, `5aaa3ec2`) | **LGPL-2.1**, supplemental notice `geos-3.12.1.txt`; the Shapely wheel itself carries no GEOS license | in `notices.txt` | LGPL-2.1 has source-availability and relinking/replacement terms for combined works; see [GEOS](#geos-lgpl-21) |
| array-api-compat | 1.16.0 | `wheels/array_api_compat-1.16.0-py3-none-any.whl` (81,744, `0464934d`), hash-pinned PyPI file | MIT, wheel license file and supplemental notice | in `notices.txt` | none |
| galerkin, meshine | 0.0.2 (openphysics `e7526cd`) | `wheels/galerkin-0.0.2-…whl` (337,695), `wheels/meshine-0.0.2-…whl` (50,748) | Apache-2.0, LICENSE and NOTICE in the wheels | NOTICE in `notices.txt` | first party; public repository |
| SIPI | 0.1.0 (sipi `bcff695`) | `wheels/sipi-0.1.0-…whl` (850,781) and the app files | Apache-2.0 | NOTICE in `notices.txt` | first party; public repository |

The Pyodide OpenBLAS recipe statically links CLAPACK 3.2.1 libf2c into the
SciPy wheel's `libopenblas.so`. The browser notices reproduce the original
AT&T, Lucent and Bellcore terms from the pinned CLAPACK archive, the license
texts referenced by the NumPy and SciPy component lists, and GEOS's Ryu
attribution. The notices also give the exact hiwire source revision.
[OpenBLAS build recipe](https://github.com/pyodide/pyodide-recipes/blob/fca76eb69471ea2eebdf50a217c7f2f2f80d5260/packages/libopenblas/meta.yaml).

### GEOS (LGPL-2.1)

Facts for the review:

- **Not statically linked into Shapely.** The `dylink.0` sections of the
  Shapely wheel show that each of Shapely's three extension modules
  (`lib`, `_geos`, `_geometry_helpers`) needs `libgeos_c.so`, and `libgeos_c.so`
  needs `libgeos.so`. Pyodide loads them as separate dynamic libraries at run time.
  GEOS travels inside the Shapely wheel file, which is one hash-checked download.
- **The lock has a separate GEOS package.** `pyodide-lock.json` also lists
  `libgeos` 3.12.1 (`libgeos-3.12.1.zip`, a shared-library package), but the Shapely
  2.0.7 package in this lock depends only on NumPy and carries its own copies; the
  stager does not download `libgeos-3.12.1.zip`.
- **Replacement on the hosted site.** The Worker refuses any file whose SHA-256
  or size differs from the manifest, and static-site pages pin the manifest hash.
  A visitor therefore cannot swap `libgeos.so` on the hosted site. All files are
  plain static files, so anyone can run a copy with a rebuilt GEOS by changing
  the files and the manifest hashes and hosting it themselves.
- **Source and build.** Pyodide 0.29.5 pins recipe release `0.29-20260507`.
  The GEOS 3.12.1 and Shapely 2.0.7 source archives match the recipe hashes.
  GEOS builds position-independent shared libraries. Shapely bundles them with
  `vendor-sharedlib: true`. Neither package recipe declares a source patch.
  [Pyodide version pin](https://github.com/pyodide/pyodide/blob/05804b32e55628ad2269655f3c5a097fb4a966ee/Makefile.envs#L18), [GEOS recipe](https://github.com/pyodide/pyodide-recipes/blob/fca76eb69471ea2eebdf50a217c7f2f2f80d5260/packages/libgeos/meta.yaml), [Shapely recipe](https://github.com/pyodide/pyodide-recipes/blob/fca76eb69471ea2eebdf50a217c7f2f2f80d5260/packages/shapely/meta.yaml).
- **Local replacement test.** A separate site used the official standalone GEOS
  modules relocated inside a repacked Shapely wheel with updated library search
  paths and integrity hashes. Chrome listed all 76 templates and calculated
  58.44685690154027 Ω for the default conformal coated microstrip before and after
  replacement. This test used prebuilt modules.

To attach the matching source and build files to a static site, pass
`--geos-source-kit /path/to/geos-source.zip` to `workbench/packaging/static_site.py`.
The archive's `source-info.json` identifies the original wheel by its
`shapely_wheel_sha256`. The build puts a download link beside the notices in
the calculator footer and records the archive path and checksum in `THIRD-PARTY.json`.
The release review state comes from the original engine manifest.

### Where the engine uses Shapely

- **galerkin and meshine** (openphysics `96aad05f`): no Shapely import and no
  Shapely requirement.
- **SIPI** imports Shapely in three modules: `polygons.py` and
  `aperture_section.py` at import time, `templates.py` inside two functions. Because
  `sipi/__init__.py` imports the first two, `import sipi` needs Shapely even for
  calculations that never call it.
- Shapely is called for: polygon traces and local dielectric regions
  (`PolygonTrace`, `DielectricRegion`, domain construction, gaps and checks),
  the normal-film (conformal) coatings, `with_surface_mask`, conductor volume
  meshes with metal cores or polygonal sections, aperture sections, and geometry
  JSON v3 polygons. Of the 76 registered templates, the 18 conformal ones
  (9 single-layer, 9 layered) call Shapely when the section is built.
- **Measured.** Every `analyze`, study, design and network request of the
  workbench test-case scripts was run natively with a profiler on Shapely
  (240 s per script): 113 calculations over 30 template ids were recorded. Only
  the three unequal normal-film templates called Shapely (10 calculations);
  microstrip, stripline, coupled, coated (planar film), coplanar, layered and
  broadside forms did not. Scripts that ran out of time, including the symmetric
  normal-film cases, are not in this count; building
  `layered_conformal_coated_microstrip` was checked separately and calls Shapely.
  In the workbench, the conformal templates are the nine **Normal-film** forms.

### Options

| Option | What changes | Effect on users | Rough cost and risk |
| --- | --- | --- | --- |
| Keep Shapely with GEOS as shipped | Nothing in code; decide what the LGPL terms require (for example publishing the GEOS source and Pyodide recipe next to the bundle, notices, documented replacement by self-hosting) | All forms available | The pinned sources and recipes are known. Public distribution depends on the maintainers'/counsel's reading of LGPL-2.1 for a dynamically loaded, hash-pinned WebAssembly module |
| (a1) Browser bundle without Shapely | Make the Shapely imports in `polygons.py` and `aperture_section.py` lazy; the browser stages no Shapely; forms and saved documents that need it are refused in the browser with a clear message; a test keeps the browser set free of Shapely | Browser loses the nine normal-film forms, polygon and aperture documents, surface masks and metal cores; the Python package and Windows executable keep them | A few days including tests. Calculations that do run are the same code, so results do not change |
| (a2) Replace Shapely with first-party polygon code | Implement union, difference and intersection with holes and multipart results, validity and area, segment/polygon distance and mitred offsets | All forms available without GEOS | Several weeks plus re-validation. Different vertex order or coordinates change meshes, so recorded values, saved results and native/browser parity need rechecking without loosening tolerances; keeping Shapely natively would mean two implementations |
| (c) Serve GEOS as separate files | Split `shapely.libs/libgeos*.so` out of the Shapely wheel (or obtain a Shapely build that uses the lock's `libgeos` package) and serve them as their own hash-checked files | All forms available | Moderate. Changes the current rule that upstream artifacts are served unmodified; a Shapely build linked to the separate `libgeos` package is not in this Pyodide lock. GEOS is already a separate dynamic module, so this changes the packaging, not the linking |

Independent of the GEOS decision, the bundled-component lists of NumPy and SciPy,
which the Pyodide wheels omit, are supplemental notices pinned by hash
(`numpy-2.2.5-LICENSES_bundled.txt`, `scipy-1.14.1-LICENSES_bundled.txt`). Staging
refuses a NumPy or SciPy version without its own list
(`notice_inventory.require_bundled_lists`), and
`workbench/tests/test_notice_inventory.py` checks the lists, that guard and that
every license, copying and notice file inside a staged wheel reaches `notices.txt`.

### Questions for the maintainers

1. Does the company rule exclude any LGPL component in a distributed web bundle,
   or only a statically linked one? GEOS is loaded here as a separate dynamic
   WebAssembly module inside the Shapely wheel.
2. Which option: keep Shapely with GEOS, (a1) a browser bundle without Shapely and
   without the nine normal-film forms and polygon/aperture documents, (a2) a
   first-party replacement, or (c) separately served GEOS files?
3. If GEOS stays: publish the GEOS 3.12.1 source and the Pyodide build recipe next
   to the bundle, or a written offer? Is replacement by self-hosting a rebuilt
   bundle enough, given that the hosted Worker refuses changed files?
4. For Pyodide (MPL-2.0) and hiwire: is a link to the upstream 0.29.5 source
   enough, or should the source be mirrored next to the bundle?
5. Who records the review as complete, and where (the `redistribution_review`
   field is copied unchanged into `THIRD-PARTY.json` and `build-report.json`)?

## Version 0.0.3 (release preparation)

This section prepares the 0.0.3 release; nothing in it has been released. The
release commit sets `pyproject.toml` and `sipi.__version__` to `0.0.3` and the
CHANGELOG heading to `## 0.0.3 - 2027-01-01`. There is no tag and no GitHub
Release, and nothing is published on PyPI, as an executable or on the website
by that commit.

- **Version number.** The maintainers chose 0.0.3 on 2026-12-14. The changes since
  0.0.2 include changed defaults (template box rule v2, `sipi.template-section/2`
  for new saved sections, `ground_modes` chosen from the section), which under the
  rule in [Versions and the changelog](#versions-and-the-changelog) would raise
  MINOR. 0.0.3 is a recorded exception for this early stage: this repository never
  published a 0.0.2 (it has no tag or GitHub Release for it), and here the name 0.0.2
  was used only for the hosted calculator and the packaging baseline. After that
  choice, on 2026-12-31, the OpenPhysics repository published its own `sipi` 0.0.2
  on PyPI ([Project name](#pypi-distribution-sipi)).
- **Order.** The web calculator is updated first. The PyPI release of SIPI is not
  scheduled: galerkin and meshine 0.0.2 are published, but SIPI 0.0.3 has not been
  regression-tested against them ([Engine requirement](#engine-requirement)), and which
  repository publishes `sipi` is undecided ([Project name](#pypi-distribution-sipi)).
  The Windows executable waits for code signing.
- **In the release commit.** The version is 0.0.3 in `pyproject.toml` and
  `sipi.__version__`, and the strings that must equal it follow: the browser
  recorder's expected SIPI wheel version, the Windows smoke test and the recording
  test constants (galerkin and meshine stay 0.0.2). The CHANGELOG's
  `## Unreleased` becomes `## 0.0.3 - 2027-01-01` with a new empty `## Unreleased`
  above it. The release commit landed on main as `524a466`, and a follow-up change
  points `workbench/packaging/engine-ref.txt` at it, because the file can name a
  commit only after that commit exists.
- **Wheel.** Built from the release commit: pure `py3-none-any`, 390 entries, 383
  files under `sipi/` (54 of them the local workbench), no tests and no bytecode.
- **Latest additions.** The latest four, all experimental, with these limits; the
  [CHANGELOG](../CHANGELOG.md) lists every change since 0.0.2:
  - *COM estimate* as the saved document `sipi.com-estimate/1` and a panel of the
    web app's eye module ([COM estimate](packages/sipi/com_estimate.md#saved-document-and-the-web-app)).
    It is an estimate checked against one reference implementation on synthetic
    channels: COM within 0.1 dB in 8 of 12 comparisons, and all 4 misses were 0.5 m
    channels. On 5 higher-loss cases the reference gave no result, so those are
    unchecked, and even where COM agrees the chosen equalizer can differ from the
    reference's. No pass or fail is shown, and `com_estimate` is not exported from `sipi`.
  - *Multilayer DC voltage drop* as `sipi.ir-drop/2`, with vias and return layers, in
    `sipi run` and the web app's DC voltage drop panel
    ([guide](power-plane-drop.md#several-layers-joined-by-vias)). DC only; the
    spreading resistance around a via contact is a high estimate (2.24 and 1.31
    times an independent 3D model in two checks), and identical vias placed
    symmetrically share the current only to about 1e-5, depending on the mesh
    ([validation](packages/sipi/plane_stack.md)).
  - *Aggressor transmitter jitter* in `sipi.eye/1`: `edge_jitter` for the edge-jitter
    eye and `timing_jitter` for the statistical eye ([aggressor jitter](packages/sipi/eye_document.md#aggressor-jitter)).
    Each lane's jitter is independent (no common clock); the bit eye and peak
    distortion carry none; per-transition aggressor jitter in the statistical eye
    is not modelled; the edge-jitter eye is one draw, so compare seeds.
  - *IBIS-AMI models*: `sipi ami-eye` and `sipi gui --allow-native-code --ami-ibs`
    run a model's `AMI_Init` in a separate process from a regular Python
    installation ([IBIS buffer data](packages/sipi/ibis.md#eye-with-ami-models-sipi-ami-eye-regular-python-installation),
    [local workbench](packages/sipi/local_ui.md#ibis-ami-models-experimental-regular-python-installation)).
    **The model's native code runs with your user's rights; the separate process
    is not a sandbox.** `--allow-native-code` is needed on every launch; the browser
    calculator and the Windows executable refuse AMI runs. `AMI_GetWave` is never
    called, and libraries a model loads itself are not hashed.
- **Upgrading.** Receipts and records saved by 0.0.2 development builds open in
  0.0.3: receipts are reported consistent, and records attach to projects in
  the workbench and in the browser. `sipi project status` shows the saved results of
  a project bundle as `stale` (`engine-changed`) until they are run again, as it does
  after any change of the installed engine; the saved records still open
  (`sipi project show --run`).
- **Web calculator.** The workspace stack has landed (sipi#108, sipi#111). The
  impedance calculator is built around its illustrated cross-section library and
  drawing: the resolved section opens from the drawing, and interactive jobs show
  mesh points and progress and can be cancelled. The channel, eye and power
  workspaces show the model line, signaling levels and plane layout beside the
  primary inputs, and PDN target violations are listed by frequency with a link to
  their graph. The [CHANGELOG](../CHANGELOG.md) entries give the details.
- **Effect on the 76 templates.** Measured on 2027-01-01, natively on Linux
  (Python 3.13, NumPy 2.5.4, SciPy 1.18.1, Shapely 2.2.0): the hosted calculator's
  engine (sipi `fb722a3`, openphysics `3948357`, from the live build report)
  against the release commit `524a466` (openphysics `51fa5e8`). Each template ran
  `catalog-analyze` through the engine's workbench adapter with the catalog's
  starting values, as on 2026-12-18. All 76 templates calculate with both engines;
  no line result is bit-identical. The largest relative change of an impedance,
  effective permittivity or delay per template is at most 9.821879344318972e-5
  (`grounded_coplanar` z0: 57.03410197695361 Ω hosted, 57.028500156272315 Ω in
  `524a466`), median 8.92e-6; 33 templates change by more than 1e-5, none by more
  than 1e-4. The same run on main `7462ee1`, whose solver sources, workbench adapter
  and engine pin differ from `524a466` only in the version strings, gave
  bit-identical results for all 76 templates. The 2026-12-18 measurement against
  main `17ff688` (openphysics `668d7a5`) gave at most 9.19e-5 and 34 templates above
  1e-5. No acceptance criterion was registered before the measurement, so these
  numbers are reported, not judged. The hosted calculator runs in Pyodide
  (WebAssembly), which this native measurement does not cover. With the generic
  0.1 mm starting widths of `tools/web_cost/measure.py`, both engines refuse
  `cutout_reference_microstrip`; the numbers above use the catalog's own starting
  values for it (cutout 0.6 mm, plane 1 mm, plane thickness 0.018 mm).
- **Redistribution review.** An internal review, not a legal review, on
  2027-01-01: the browser bundle staged from main `7462ee10` with openphysics
  `51fa5e89` was compared file by file with the hosted bundle (runtime manifest
  `3d816eed`, reviewed internally on 2026-12-04). The Pyodide 0.29.5 runtime and
  its licenses, the NumPy 2.2.5, SciPy 1.14.1 and Shapely 2.0.7 wheels with their
  132 native files, array-api-compat 1.16.0 and the 23 supplemental notices are
  identical, so the GEOS source archive reviewed for that Shapely wheel still
  applies. The SIPI, galerkin and Meshine wheels are pure Python with no native
  files; galerkin's NOTICE adds PyAMG (MIT; the optional `amg` extra, not bundled)
  and the FMI 3.0.2 function types (BSD-2-Clause). `browser.py` writes this review
  text only when a staged bundle has the recorded digest of these inputs
  (`workbench/packaging/redistribution_review.py`); any other bundle keeps
  `incomplete; internal validation only`. The maintainers decided on 2027-01-01 to
  use this internal review for the 0.0.3 browser bundle without a separate legal
  review; it is not a legal clearance. The Windows executable's review is
  incomplete.
- **Point limit in the browser.** Interactive impedance calculations, width searches
  and tolerance studies in the browser keep the 300,000-point mesh limit again
  (sipi#124). A search of `coupled_coated_unbacked_coplanar` or
  `coupled_layered_grounded_coplanar` whose refined check stops at the limit runs
  once more on its coarser mesh, and the status line shows the fifteen-minute and
  retry notes for it. The desktop application keeps running interactive jobs
  without the limit. See [default mesh validation](packages/sipi/default-mesh.md)
  and the [cost guide](../workbench/COST.md).

## Versions and the changelog

- One SIPI version per release, shared by the PyPI distribution, the browser bundle
  and the executable. `pyproject.toml` and `sipi.__version__` must be equal
  (checked by `tools/check_release.py` and the installed wheel test).
- Versions follow PEP 440 `MAJOR.MINOR.PATCH`, with `aN`, `bN` or `rcN` for
  pre-releases. While the major version is 0, a release with a changed default,
  a removed public name or a refused saved document raises MINOR; other releases
  raise PATCH. 0.0.3 is a recorded exception to this rule ([Version 0.0.3](#version-003-release-preparation)).
- Saved JSON schema versions (for example `sipi.template-section/2`) are independent
  of the package version and change only with the document contract.
- Between releases the version stays at the next planned release. Development
  builds are identified by commit and wheel SHA-256, not by version.
- New CHANGELOG entries go at the top, under `## Unreleased`, in English and Korean.
  At a release, the maintainer renames that heading to `## X.Y.Z - YYYY-MM-DD` and
  starts a new empty `## Unreleased` above it. `tools/check_release.py --release`
  requires the `## X.Y.Z` heading.
- A release tag is an annotated `vX.Y.Z` on a main commit whose main-push Validate run
  passed (a pull request's Validate runs only the fast source subset, so it does not count).
  Only a maintainer creates it; no workflow creates tags.

## Engine requirement

During development `dependencies.json` names the openphysics commit the CI builds
galerkin and meshine from, and `published_release_compatibility` is the string
`"not yet verified"`. A release instead depends on published engine versions:

The `0.1.0` engine versions below are examples; use the versions actually published and tested.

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
4. The release pull request's fast Validate passes; merge it to main. Then the main push
   Validate (the full Linux installed suite) and, for the macOS and Windows suites, the daily
   full run must pass on that main commit before step 5: since 2026-12-23 a pull request runs
   only the fast Linux source subset.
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
