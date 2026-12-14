# Application shell

[한국어](SHELL.ko.md)

In **Loss & channel**, the line schematic follows the entered length. **Eye & signal quality** shows a signaling-level example for the selected modulation. **Power delivery** shows the entered plane outline, holes and ports. Select a port beneath the drawing to edit its table entry. Expand the settings beside each drawing for detailed inputs.

`ui/sipi.html` is the start of the single SIPI application: one page with module
tabs, one calculation engine and a status bar. The local server serves it at
`/sipi.html` (after the origin in the printed launch URL, before `#token=…`), and
the browser staging copies it with the other pages. `index.html`, `saved.html`
and `pair-preview.html` are unchanged and remain available.

## Modules and routes

| Tab | Route | Content |
|---|---|---|
| 1 Impedance & stackup | `#/impedance` (default) | the differential-pair workspace of `pair-preview.html` |
| 2 Loss & channel | `#/channel` | model lines, Touchstone, mixed mode, cascades ([CHANNEL.md](CHANNEL.md)) |
| 3 Eye & signal quality | `#/eye` | saved NRZ and PAM4 eye analyses ([EYE.md](EYE.md)) |
| 4 Power delivery | `#/power` | plane-pair PDN impedance against a target ([POWER.md](POWER.md)) |

Routes use the URL fragment, so a static host needs no rewrite rules. A route
names a screen only; inputs are never put in the URL. An unknown route opens
the impedance module. Switching tabs keeps each module's state.

The impedance module reads the markup of `pair-preview.html` and mounts the same
code (`mountPairPreview`), so both pages behave the same except for out-of-date
results (below). The calculation requests, limits and saved files are those
documented in [PAIR_PREVIEW.md](PAIR_PREVIEW.md).

## Engine, progress and results

- The engine chip in the header names the engine that produced the results:
  SIPI version and, in the browser, the engine commit. It opens a panel with the
  shared commit, Pyodide version, asset-manifest SHA-256 and WebAssembly heap
  (browser) or the build information (installed or Windows host). Before the
  first browser calculation the engine is not loaded; **Load the engine now**
  loads it without calculating.
- The status bar shows the loading stage (with verified megabytes), then the
  elapsed calculation time, then the duration of the last calculation, or that
  it failed or was cancelled. Cancelling still stops the Worker (browser) or the
  calculation process (local host); the next browser calculation reloads the engine.
- After an edit, a result stays visible but is marked **Out of date**, struck
  through and dimmed, and cannot be exported or kept as comparison A until it is
  calculated again. The standalone `pair-preview.html` still hides it.
- Keyboard focus is kept across a task: in the eye, TDR and power panels focus moves to
  **Cancel** while a task runs, as in the cross-section form; in every panel it returns to
  the control that started the task when it ends, unless you have moved it elsewhere.

## Width searches on phones

On a constrained device (a phone or tablet-sized touch screen, a browser that
reports at most 4 GB of memory, or a mobile user agent), width searches and
studies are not started. The module reports that the calculation is limited to a
computer, and **Save input for a computer** downloads the search as a saved
document (`sipi-width-search.json`, built by the engine without a field solve).
Open it in the SIPI desktop application or run `sipi run sipi-width-search.json
--output result.json`. Single calculations and conductor loss still run on the
device. The device test is a rule of thumb, not a measurement of free memory.

## Projects in the browser

The project bar above the modules keeps several designs of one project in this
browser (IndexedDB), so they survive a reload. **Copy as new design** duplicates
the current inputs; the list switches between designs, each with its own inputs
and material label; **Design name** renames; **Delete design** removes a design
that is not yet in a project file, after a confirmation. Results are not stored;
calculate again after switching or reloading. A project title or design name being
typed is kept while the engine status changes, and is stored when the field is
left.

- **Export project** writes `sipi-project.json`, an engine `sipi.project/1`
  file, through the engine's project actions: it creates the project the first
  time, then updates designs in place and adds new ones, so records already in
  an opened file are kept. The desktop application and `index.html` open it.
  Designs in the file cannot be deleted (the engine keeps their history), and the
  project title is fixed once the file exists.
- **Open file…** opens a `sipi.project/1` file (every design must be an editable
  symmetric microstrip or stripline pair, otherwise nothing changes) or adds a
  `sipi.template-section/1` or `/2` design.
- New designs in the shell are `sipi.template-section/2`. Opened version-1
  designs stay version 1 when exported. Width-search and study documents keep the
  engine's version-1 boxes. The pair forms always have an explicit box, so both
  versions describe the same geometry.
- Material labels and notes and the active design are stored
  in this browser only; the engine file formats have no place for them.
- The note under the bar says whether the project is stored only in this
  browser, when it was last exported, or that storage is unavailable (for
  example some private windows; then nothing survives a reload). Opening another
  project or starting a new one asks first when there are unexported changes.
  Two open shell pages share one stored project; the last change wins.

The project bar is locked while a calculation runs. Check with
`node --test workbench/tests/workspace.test.mjs` and
`node workbench/tests/project-workspace-browser.mjs STAGED_DIR`.

## Any registered cross-section

The versioned static browser site opens the illustrated library directly. Use
`?lang=en` or `?lang=ko` on its entry URL to choose the language. Returning to
the library reopens a catalog design in the current project and retains its edits.

**Add any cross-section** in the project bar starts a design from the engine's
catalog of every registered template (`sipi._template_registry`), not only the
two guided pairs. A template added to the registry appears without workbench
changes. Use **Browse structures** to compare section drawings. Choose a structure
family, then a signal arrangement, and select a drawing to edit that structure.
Switching families or arrangements, or choosing the current drawing again, keeps
your dimensions and results. The colors identify signals, grounds, dielectric
layers and coatings. Drawings illustrate topology. **Show resolved geometry** shows the
section built from your inputs. The view generates one field per template argument:
lengths in mm (`offset` is signed), relative permittivities and loss tangents as
plain numbers. Arguments whose engine default is `None` (boxes, air heights, top
widths, trace heights) start as **Automatic**. Starting values are examples that
build a valid section for every template; they are not a supplier stack-up.

- **Calculate impedance** shows the scalar the forms use for that template:
  characteristic impedance for single lines, differential and common impedance
  for symmetric pairs, and the forward differential impedance (Ic = 0) for
  unequal and broadside-type pairs. It is the quasi-static, lossless result of the
  same document that **Save design** writes, so automatic boxes follow its
  version (v2 for new designs). Width searches and studies are offered only for
  the 48 templates with a guided form, with those forms' policies (below).
- **Show resolved geometry** is available as soon as the template opens. Select it after an edit to view the updated geometry. **Show structure diagram** returns to the annotated view.
- **Save design** and **Open design** use `sipi.template-section/2` (or keep
  `/1` for an opened version-1 file). Values not edited after opening are saved
  as the exact numbers in the file. Edits mark a result out of date.
- In a project, catalog designs are exported and reopened like pair designs. A
  design the guided pair form cannot show (any other template, or a pair with a
  top width) opens in the catalog view. `index.html` opens such projects only
  when it has a form for every design.

The adapter actions are `catalog` (template list with argument kinds, defaults,
summary and impedance quantity), `catalog-document`, `catalog-open` and
`catalog-analyze`; they accept any registered template and do not change the
48 workbench forms. Check with `node --test workbench/tests/catalog.test.mjs`,
`node workbench/tests/catalog-browser.mjs STAGED_DIR` and
`python -m pytest -q workbench/tests/test_catalog.py`.

### Find a value, tolerance studies and computer results

For the 48 cross-sections that have a guided workbench form, and for 23 more
catalog templates validated at the 0.5 Ω default with the search policy of their nearest form
([CATALOG_TOOLS.md](CATALOG_TOOLS.md): method, per-template times and mesh points),
the catalog view adds three tools. The other registered template says plainly
that only **Calculate** is available until its search and study policies are
validated.

- **Find a value** searches the width (for unequal pairs, the chosen left or
  right width; for validated catalog templates only the widths listed there) between explicit bounds for a target impedance. It uses the
  workbench's reviewed search for that template: a separately refined result must
  meet the tolerance (on the automatic mesh a missed first check is corrected on the
  refined mesh, at most three refined steps; with a fixed mesh the initial result must
  meet it as well; [COST.md](COST.md#width-search-defaults)), within the 32-evaluation and
  300,000-point limits and the fifteen-minute limit of a search. Bounds that do not bracket the target
  fail with the search history. **Use this value** writes the found value into
  the form; calculate again for a result.
- **Tolerance study** varies one input (sweep) or one or two inputs (corners,
  independent uniform samples) from the reviewed set for that template, with the
  nominal resolved mesh for every sample. Failed samples stay in the table and
  withhold the summary; uniform samples do not certify manufacturing yield.
  **Export study** downloads the request and complete reply.
- Searches and studies run on the engine's resolved parameters of the current
  design, so automatic boxes are the ones recorded in its document version.
- On a phone or other constrained device neither starts; the shell saves the
  search as a document for a computer (`sipi run FILE --output result.json`).
- **Result from a computer** opens that `sipi.execution-receipt/1` without
  running it. The adapter's `receipt-open` recomputes the request identity from
  the receipt's own input and controls and reports whether the identity, input
  hash and execution input agree; an edited receipt is shown with a warning and
  its value cannot be applied. A consistent search result for the current
  template can be applied with **Use this value**.

Check with `node --test workbench/tests/catalog-tools.test.mjs`,
`node workbench/tests/catalog-browser.mjs STAGED_DIR`,
`node workbench/tests/catalog-tools-browser.mjs STAGED_DIR` (with a real engine it
runs two width searches on the catalog's `coupled_microstrip` at 100 Ω with the default
0.5 Ω tolerance; the native run of that request passes with a refinement shift of 0.054 Ω), `python -m pytest -q workbench/tests/test_receipt_open.py`
and `python -m pytest -q workbench/tests/test_catalog_search.py`.

## Checks

```sh
node --test workbench/tests/jobs.test.mjs
node workbench/tests/shell-browser.mjs STAGED_DIR
```

The browser check covers routing and history, the module screens, loading and
calculation status, the engine identity and manifest hash beside results,
out-of-date marking, a desktop width search, the phone hand-off and its saved
file, a phone calculation, phone layout overflow and absence of remote requests.

`node workbench/tests/i18n-browser.mjs STAGED_DIR` also checks, through the accessible
names the browser computes, that the language toggle and the preset buttons are named
with their visible text in both languages (WCAG 2.5.3), and that the header link of
`index.html` has at least 4.5:1 contrast. These are automated checks in headless
Chromium only; the app has not been tried with a screen reader (VoiceOver, NVDA, JAWS,
TalkBack).

`node workbench/tests/a11y-browser.mjs STAGED_DIR` (about 1 min) checks, from computed
styles, `sipi.html` (`#/impedance`, `#/channel`, `#/eye`, `#/power` in English and Korean),
`index.html` and `saved.html` at 1280 × 900: every visible text has WCAG 1.4.3 AA contrast
with the background behind it (4.5:1, 3:1 for large text; disabled controls and text hidden
from assistive technology are exempt), there is exactly one visible `main` landmark and it is
not inside another landmark, and there is exactly one visible level-1 heading. `#routes` is
the page's one `main`, around every module; the guided pair form comes in as a plain
container (`#pair-view`). Text drawn over a background image (the labels of the
cross-section drawing) is listed in the driver's output, not measured. An automated scan with
axe-core 4.14.1 (2026-12-09, from a scratch copy, not a dependency) of the same pages reports
no contrast, landmark or heading findings; it still reports that the five editable dimensions
of the pair drawing (`g[data-dimension]`, named «Edit trace width» and so on) do not contain
their visible value in their name (WCAG 2.5.3), which is not changed here.
