// "Any cross-section" view of the impedance module: forms generated from the engine's
// catalog of registered templates (adapter action `catalog`). Calculations and files use
// the adapter's catalog-* actions; this file only builds requests and shows replies.
import {attachNumberControl} from './number-control.js';
import {dimensionDrawing, drawingSvg} from './dimension-drawing.js';
import {describeSection, mountSectionLibrary} from './section-library.js';
import {refinementAdvice, adviceText, retryNote} from './search-advice.js';

export const LENGTH_KINDS = new Set(['length', 'signed_length']);
const QUANTITY = {
  z0: 'Characteristic impedance',
  z_diff: 'Differential impedance (symmetric pair)',
  z_diff_forward: 'Forward differential impedance (Ic = 0)',
};
// Example starting values in mm (lengths) or plain numbers; the engine checks every value.
const STARTERS = {width: '0.3', left_width: '0.3', right_width: '0.25', lower_width: '0.3', upper_width: '0.3',
  lower_top_width: '0.28', upper_top_width: '0.28', gap: '0.2', ground_gap: '0.2', ground_width: '1',
  substrate_height: '0.2', plane_spacing: '1', lower_height: '0.2', upper_height: '0.3', gap_lower_height: '0.1',
  trace_height: '0.3', thickness: '0.035', left_thickness: '0.035', right_thickness: '0.035',
  lower_thickness: '0.035', upper_thickness: '0.035', coating_height: '0.05', coating_thickness: '0.02', offset: '0'};

export function humanize(name) {
  // Capitalise the words first: a leading symbol (εr, tan δ) keeps its own case.
  const text = name.replace(/_/g, ' ');
  return (text.charAt(0).toUpperCase() + text.slice(1)).replace(/\beps r\b/i, 'εr').replace(/\btan delta\b/i, 'tan δ');
}
export function family(name) {
  const signals = name.startsWith('asymmetric_') ? 'Unequal pairs' : (name.startsWith('coupled_') || name.includes('broadside')) ? 'Pairs' : 'Single lines';
  const place = name.includes('broadside') ? 'broadside' : name.includes('stripline') ? 'between two planes'
    : name.includes('unbacked') ? 'unbacked coplanar' : name.includes('grounded_coplanar') ? 'grounded coplanar' : 'microstrip';
  return `${signals} · ${place}`;
}
export function groupTemplates(catalog) {
  const groups = new Map();
  for (const entry of [...catalog.templates].sort((a, b) => a.template.localeCompare(b.template))) {
    const key = family(entry.template);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(entry);
  }
  return [...groups.entries()].sort(([a], [b]) => a.localeCompare(b));
}
// Starting values for templates whose general ones are refused by the engine: the
// cutout's plane strip would end exactly at the trace edge with 0.1 mm widths.
export const TEMPLATE_STARTERS = {cutout_reference_microstrip: {cutout_width: '0.6', plane_width: '1', plane_thickness: '0.018'}};
export function starter(parameter, template) {
  if (template && Object.hasOwn(TEMPLATE_STARTERS[template] ?? {}, parameter.name)) return TEMPLATE_STARTERS[template][parameter.name];
  if (parameter.nullable) return null; // automatic (engine default)
  if (parameter.default !== null && parameter.default !== undefined) return String(LENGTH_KINDS.has(parameter.kind) ? Number((parameter.default * 1e3).toPrecision(12)) : parameter.default);
  if (Object.hasOwn(STARTERS, parameter.name)) return STARTERS[parameter.name];
  if (parameter.kind === 'relative_permittivity') return parameter.name.startsWith('coating') ? '3.5' : '4';
  if (parameter.kind === 'loss_tangent') return '0';
  return LENGTH_KINDS.has(parameter.kind) ? '0.1' : '1';
}
export function newState(entry, schema = 'sipi.template-section/2') {
  return {kind: 'catalog', template: entry.template, values: Object.fromEntries(entry.parameters.map(p => [p.name, starter(p, entry.template)])),
    mesh: null, schema, material: {label: 'Example values — use your board’s data', note: ''}};
}
// Engine request: lengths entered in mm become metres; null keeps an automatic (None) argument.
// Values of an opened design that were not edited are sent as their exact saved SI numbers.
export function catalogRequest(state, entry, action) {
  const parameters = {}, edited = new Set(state.changed ?? []);
  for (const p of entry.parameters) {
    if (state.si && Object.hasOwn(state.si, p.name) && !edited.has(p.name)) { parameters[p.name] = state.si[p.name]; continue; }
    const value = state.values[p.name];
    if (value === null) { if (!p.nullable) throw new Error(`${humanize(p.name)} needs a value.`); parameters[p.name] = null; continue; }
    const text = String(value ?? '').trim();
    if (!text) { if (p.required) throw new Error(`Enter ${humanize(p.name).toLowerCase()}.`); continue; }
    const number = Number(text);
    if (!Number.isFinite(number)) throw new Error(`${humanize(p.name)} must be a number.`);
    parameters[p.name] = LENGTH_KINDS.has(p.kind) ? number * 1e-3 : number;
  }
  return {action, template: state.template, parameters, ...(state.mesh ? {mesh: {...state.mesh}} : {}), schema: state.schema};
}
// A state for an engine catalog-open/catalog-document reply (exact SI values shown in mm).
export function stateFromReply(reply, entry, label = '') {
  const values = {};
  for (const p of entry.parameters) {
    const v = reply.parameters[p.name];
    values[p.name] = v === null || v === undefined ? (p.nullable ? null : '') : String(LENGTH_KINDS.has(p.kind) ? Number((v * 1e3).toPrecision(12)) : v);
  }
  return {kind: 'catalog', template: reply.template, values, si: {...reply.parameters}, changed: [], mesh: {...reply.document.mesh}, schema: reply.schema, label,
    material: {label: 'Imported design — material not identified', note: ''}};
}
export function quantityLabel(quantity) { return QUANTITY[quantity] ?? quantity; }

// Keep the engineering diagnostic available without repeating it above the form.
export function meshLimitSummary(message, isSearch = false) {
  const limit = /^(?:mesh point limit during (?:search|root|refinement): )?more than (\d+) points; check sizes \/ min_angle/i.exec(message);
  if (!limit) return null;
  const count = Number(limit[1]).toLocaleString('en-US');
  return isSearch ? `The mesh exceeded ${count} points. No width was verified for this target.`
    : `The mesh exceeded ${count} points. No impedance result is available.`;
}

const toSI = (entry, name, value) => LENGTH_KINDS.has(entry.parameters.find(p => p.name === name)?.kind) ? value * 1e-3 : value;
const fromSI = (entry, name, value) => LENGTH_KINDS.has(entry.parameters.find(p => p.name === name)?.kind) ? Number((value * 1e3).toPrecision(10)) : value;
// Searches and studies use the engine's resolved parameters (explicit boxes), so the
// version-1 form policies describe the same geometry as the saved document.
export function searchRequest(entry, resolved, mesh, {variable, target, lower, upper, tolerance}) {
  if (!entry.search_variables?.includes(variable)) throw new Error('Searches are not validated for this cross-section or input.');
  if (![target, lower, upper, tolerance].every(Number.isFinite) || lower >= upper) throw new Error('Enter a target, increasing bounds and a tolerance.');
  return {action: 'design', template: entry.template, parameters: {...resolved}, ...(mesh ? {mesh: {...mesh}} : {}),
    design: {target, bounds: [toSI(entry, variable, lower), toSI(entry, variable, upper)], tolerance, ...(variable === 'width' ? {} : {variable})}};
}
export function studyRequest(entry, resolved, mesh, {mode, variables, points, seed}) {
  const used = variables.filter(v => v.parameter);
  if (!used.length || used.length > (mode === 'sweep' ? 1 : 2)) throw new Error(mode === 'sweep' ? 'A sweep varies one input.' : 'Choose one or two inputs.');
  for (const v of used) {
    if (!entry.study_variables?.includes(v.parameter)) throw new Error(`Studies are not validated for ${humanize(v.parameter).toLowerCase()} here.`);
    if (!Number.isFinite(v.lower) || !Number.isFinite(v.upper) || v.lower >= v.upper) throw new Error('Each input needs increasing finite bounds.');
  }
  return {action: 'study', template: entry.template, parameters: {...resolved}, ...(mesh ? {mesh: {...mesh}} : {}),
    study: {mode, variables: used.map(v => ({parameter: v.parameter, lower: toSI(entry, v.parameter, v.lower), upper: toSI(entry, v.parameter, v.upper)})), points, seed}};
}
// The value a design result or receipt sets, in the form's display unit.
export function displayValue(entry, name, value) { return String(fromSI(entry, name, value)); }

// Schematic of an engine cross-section document: layers stacked from y=0, traces as boxes.
export function drawSection(svg, section) {
  const ns = 'http://www.w3.org/2000/svg', node = (name, attrs, text) => {
    const e = document.createElementNS(ns, name); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v); if (text) e.textContent = text; return e;
  };
  const traces = section.traces ?? [], layers = section.layers ?? [];
  const total = layers.reduce((s, l) => s + l.thickness, 0);
  const xs = traces.flatMap(t => [t.x - Math.max(t.width, t.top_width ?? 0) / 2, t.x + Math.max(t.width, t.top_width ?? 0) / 2]);
  const span = Math.max(...xs.map(Math.abs), 1e-6) * 2.6;
  const copperTop = Math.max(...traces.map(t => t.y + t.thickness), 0);
  const height = Math.min(total, Math.max(copperTop * 1.6, span * 0.6)) || total || 1e-3;
  const W = 800, H = 360, sx = W / span, sy = (H - 40) / height, X = x => W / 2 + x * sx, Y = y => H - 20 - y * sy;
  svg.replaceChildren(); svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  let y0 = 0;
  for (const layer of layers) {
    const top = Math.min(y0 + layer.thickness, height);
    if (y0 < height) {
      svg.append(node('rect', {x: 0, y: Y(top), width: W, height: Math.max(Y(y0) - Y(top), 0), class: layer.eps_r > 1 ? 'cat-dielectric' : 'cat-air'}));
      svg.append(node('text', {x: 8, y: Y(top) + 14, class: 'cat-label'}, `${layer.name} · εr ${layer.eps_r}`));
    }
    y0 += layer.thickness;
  }
  if (section.box?.bottom === 'ground') svg.append(node('rect', {x: 0, y: Y(0), width: W, height: 6, class: 'cat-ground'}));
  if (section.box?.top === 'ground' && total <= height) svg.append(node('rect', {x: 0, y: Y(total) - 6, width: W, height: 6, class: 'cat-ground'}));
  for (const t of traces) {
    const bottom = t.width, top = t.top_width ?? t.width, yb = Y(t.y), yt = Y(t.y + Math.max(t.thickness, height / 200));
    svg.append(node('polygon', {points: [[X(t.x - bottom / 2), yb], [X(t.x + bottom / 2), yb], [X(t.x + top / 2), yt], [X(t.x - top / 2), yt]].map(p => p.join(',')).join(' '),
      class: t.ground ? 'cat-ground' : 'cat-copper'}));
    if (!t.ground) svg.append(node('text', {x: X(t.x), y: yt - 6, class: 'cat-label', 'text-anchor': 'middle'}, t.name));
  }
  svg.append(node('text', {x: W - 8, y: 14, class: 'cat-label', 'text-anchor': 'end'}, 'Schematic · not to scale · calculation box extends further'));
}

export function mountCatalog(root, {transport, onEdit = () => {}, catalog: given = null}) {
  let catalog = given, entries = new Map(), state = null, latest = null, generation = 0, busy = false;
  root.innerHTML = `<section class="catalog" aria-labelledby="cat-heading">
    <header class="catalog-title"><h1 id="cat-heading">Impedance calculator</h1></header>
    <div class="catalog-board">
      <details class="section-library" open>
        <summary><strong>Cross-section library</strong><span id="cat-count" class="tag"></span></summary>
        <div class="xs-layout">
          <div class="xs-rail"><h3>Structure family</h3><div class="xs-families" role="group" aria-label="Structure family"></div></div>
          <div class="xs-content"><h3 class="xs-family-title"></h3>
            <div class="xs-signals" role="group" aria-label="Signal arrangement"></div>
            <div class="xs-cards" role="group" aria-label="Cross-section variants"></div>
          </div>
        </div>
      </details>
      <section class="cat-view" aria-labelledby="cat-structure">
        <div class="cat-view-heading"><h2 id="cat-structure" class="xs-current"></h2><p class="cat-classification"><span id="cat-arrangement"></span><span id="cat-variant"></span></p></div>
        <figure class="cat-figure">
          <div class="cat-sheet">
            <div id="cat-topology" role="img" aria-label="Cross-section dimensions" aria-describedby="cat-dimension-note"></div>
            <div id="cat-resolved" hidden><svg id="cat-drawing" class="cat-drawing" role="img" aria-label="Cross-section schematic"></svg></div>
          </div>
          <figcaption><span>Schematic · not to scale</span><button id="cat-view-toggle" type="button" aria-controls="cat-topology cat-resolved" disabled><span class="to-resolved">Show resolved geometry</span><span class="to-schematic">Show structure diagram</span></button>
            <div class="xs-legend"><span class="key-trace">Signal</span><span class="key-ground">Ground</span><span class="key-core">Dielectric</span><span class="key-mask" hidden>Coating</span></div>
          </figcaption>
          <div id="cat-dimension-guide"><span id="cat-dimension-symbol" class="dim-badge" data-i18n-skip hidden></span>
            <span id="cat-dimension-caption"></span><strong id="cat-dimension-value"></strong>
            <span id="cat-dimension-note">Select an input to locate it on the drawing.</span></div>
        </figure>
        <div class="cat-output"><h3>Impedance result</h3><p id="cat-quantity" class="hint"></p>
          <div id="cat-result" hidden><p class="stale-note" role="note" hidden>Out of date: this result does not match the current inputs. Calculate again to update it; it cannot be exported.</p>
            <div class="metrics" id="cat-metrics"></div>
            <p class="hint">Quasi-static, lossless line quantities of this cross-section; not a channel, loss or compliance result. Check mesh and box sensitivity separately.</p>
            <button id="cat-export" data-current-only type="button">Export calculation record</button>
            <details><summary>Calculation details &amp; resolved mesh</summary><pre id="cat-details"></pre></details></div>
        </div>
      </section>
      <section class="cat-inspector" aria-labelledby="cat-input-heading">
        <h2 id="cat-input-heading">Geometry inputs</h2>
        <form id="cat-form" hidden>
          <select id="cat-template" aria-label="Cross-section" hidden></select>
          <div class="fields" id="cat-fields"></div>
          <details id="cat-optional"><summary>Optional dimensions</summary><div class="fields" id="cat-optional-fields"></div></details>
          <div class="cat-actions"><button id="cat-calculate" class="primary" type="submit">Calculate impedance</button></div>
          <details class="cat-design-files"><summary>Design files</summary>
            <div class="files"><button id="cat-save" type="button">Save design</button><button id="cat-open" type="button">Open design</button><input id="cat-file" type="file" accept=".json,application/json" hidden></div></details>
          <details class="cat-input-notes"><summary>Input conventions</summary><p class="hint" id="cat-summary"></p>
            <p class="hint">Lengths in mm. “Automatic” leaves the engine's own default (for boxes, the version-2 rule recorded in the saved design). Starting values are examples, not a supplier stack-up.</p></details>
        </form>
        <p id="cat-status" class="status" role="status" aria-live="polite">Loading the template catalog from the engine…</p>
        <details id="cat-error-details" hidden><summary>Engine details</summary><pre></pre></details>
      </section>
    </div>
    <p id="cat-tools-note" class="hint"></p>
    <section class="cat-tool" aria-labelledby="cat-search-heading"><h3 id="cat-search-heading">Find a value</h3>
      <form id="cat-search-form"><div class="fields">
        <label>Change<select id="cat-search-variable"></select></label>
        <label>Target · Ω<input id="cat-target" type="number" value="100" min="0.01" step="any" required></label>
        <label>Minimum<input id="cat-lower" type="number" value="0.1" step="any" required></label>
        <label>Maximum<input id="cat-upper" type="number" value="0.6" step="any" required></label>
        <label>Tolerance · Ω<input id="cat-tolerance" type="number" value="0.5" min="0.001" step="any" required></label></div>
        <button id="cat-search-run" class="primary" type="submit">Find value</button></form>
      <p class="hint">The engine searches with this template's reviewed mesh policy; the initial and a separately refined result must both meet the tolerance. Bounds must bracket the target.</p>
      <div id="cat-search-result" hidden><p id="cat-search-summary"></p><p id="cat-search-advice" class="hint" hidden></p><button id="cat-search-apply" type="button">Use this value</button>
        <details><summary>Search history</summary><pre id="cat-search-history"></pre></details></div></section>
    <section class="cat-tool" aria-labelledby="cat-study-heading"><h3 id="cat-study-heading">Tolerance study</h3>
      <form id="cat-study-form"><div class="fields">
        <label>Mode<select id="cat-study-mode"><option value="corners">Corners of the bounds</option><option value="monte_carlo">Independent uniform samples</option><option value="sweep">Sweep one input</option></select></label>
        <label>Input 1<select id="cat-study-var1"></select></label><label>Low<input id="cat-study-low1" type="number" step="any"></label><label>High<input id="cat-study-high1" type="number" step="any"></label>
        <label>Input 2<select id="cat-study-var2"></select></label><label>Low<input id="cat-study-low2" type="number" step="any"></label><label>High<input id="cat-study-high2" type="number" step="any"></label>
        <label>Samples<input id="cat-study-points" type="number" value="8" min="2" max="32" step="1"></label><label>Seed<input id="cat-study-seed" type="number" value="1" min="0" step="1"></label></div>
        <button id="cat-study-run" class="primary" type="submit">Run study</button></form>
      <p class="hint">All samples use the nominal resolved mesh. Failed samples stay in the table and withhold the summary. Independent uniform samples do not certify manufacturing yield.</p>
      <div id="cat-study-result" hidden><p id="cat-study-summary"></p><div class="table-scroll"><table><thead><tr id="cat-study-head"></tr></thead><tbody id="cat-study-rows"></tbody></table></div>
        <button id="cat-study-export" type="button">Export study</button></div></section>
    <section class="cat-tool" aria-labelledby="cat-receipt-heading"><h3 id="cat-receipt-heading">Result from a computer</h3>
      <p class="hint">Open the receipt that “sipi run FILE --output result.json” wrote for a saved search or study. It is checked against its own input, not run again.</p>
      <button id="cat-receipt-open" type="button">Open result…</button><input id="cat-receipt-file" type="file" accept=".json,application/json" hidden>
      <div id="cat-receipt" hidden><p id="cat-receipt-summary"></p><button id="cat-receipt-apply" type="button" hidden>Use this value</button>
        <details><summary>Receipt details</summary><pre id="cat-receipt-details"></pre></details></div></section>
  </section>`;
  const $ = id => root.querySelector('#' + id);
  const library = mountSectionLibrary(root, id => {
    const select = $('cat-template'); select.value = id; select.dispatchEvent(new Event('change'));
  });
  const say = (text, tone = '') => {
    const status = $('cat-status');
    status.textContent = text;
    for (const name of ['error', 'busy', 'success']) status.classList.toggle(name, tone === name);
    const details = $('cat-error-details');
    details.hidden = true;
    details.open = false;
    details.querySelector('pre').textContent = '';
  };
  function reportError(error) {
    if (error.name === 'AbortError') { say('Calculation cancelled.'); return; }
    const summary = meshLimitSummary(error.message);
    say(summary ?? error.message, 'error');
    if (summary) {
      const details = $('cat-error-details');
      details.querySelector('pre').textContent = error.message;
      details.hidden = false;
    }
  }
  const entry = () => entries.get(state.template);
  function setStale(on) { const r = $('cat-result'); r.classList.toggle('stale', on); r.querySelector('.stale-note').hidden = !on; $('cat-export').disabled = on; }
  function lock(on) {
    busy = on;
    const e = state && entries.get(state.template), validated = Boolean(e && (e.search_variables.length || e.study_variables.length));
    for (const el of root.querySelectorAll('button, input, select'))
      el.disabled = on || (el.id === 'cat-export' && $('cat-result').classList.contains('stale')) || (!validated && Boolean(el.closest('#cat-search-form, #cat-study-form')));
  }
  let drawing, selectedDimension = '';
  function selectDimension(name) {
    const guide = drawing?.guides.get(name);
    selectedDimension = guide ? name : '';
    const sheet = $('cat-topology');
    sheet.classList.toggle('has-selection', Boolean(guide));
    sheet.classList.toggle('selected-coating', guide?.mark.axis === 'coating');
    for (const layer of sheet.querySelectorAll('[data-material]')) layer.classList.toggle('dim-active-material', layer.dataset.material === guide?.mark.layer);
    for (const mark of sheet.querySelectorAll('[data-dimension]')) mark.classList.toggle('selected', mark.dataset.dimension === name);
    for (const field of $('cat-form').querySelectorAll('[data-parameter]')) field.classList.toggle('dim-selected', field.dataset.parameter === name);
    const badge = $('cat-dimension-symbol');
    badge.hidden = !guide;
    badge.textContent = guide?.symbol ?? '';
    $('cat-dimension-caption').textContent = guide ? (guide.caption ?? humanize(name)) : '';
    $('cat-dimension-note').textContent = guide?.description ?? 'Select an input to locate it on the drawing.';
    const val = guide ? state.values[name] : '';
    const unit = guide && LENGTH_KINDS.has(entry().parameters.find(p => p.name === name).kind) ? ' mm' : '';
    $('cat-dimension-value').textContent = val === null ? 'Automatic' : val ? val + unit : '';
  }
  $('cat-form').addEventListener('focusin', event => {
    const field = event.target.closest('[data-parameter]');
    if (field && event.target.matches('input')) { drawingMode(false); selectDimension(field.dataset.parameter); }
  });
  $('cat-topology').addEventListener('click', event => {
    const name = event.target.closest('[data-dimension]')?.dataset.dimension;
    if (!name || busy) return;
    const input = $('cat-param-' + name);
    if (input.closest('details')) input.closest('details').open = true;
    selectDimension(name);
    (input.hidden ? input.closest('label').querySelector('input[type=checkbox]') : input).focus();
  });
  function renderFields() {
    const e = entry(); $('cat-template').value = state.template; library.select(state.template, humanize(state.template)); renderTools();
    $('cat-summary').textContent = e.summary; $('cat-quantity').textContent = `Result: ${quantityLabel(e.quantity)}.`;
    drawing = dimensionDrawing(describeSection(e.template), e.parameters);
    $('cat-topology').innerHTML = drawingSvg(drawing);
    const fields = e.parameters.map(p => {
      const label = document.createElement('label'); label.dataset.parameter = p.name;
      const unit = LENGTH_KINDS.has(p.kind) ? ' · mm' : '';
      const input = Object.assign(document.createElement('input'), {type: 'number', step: 'any', required: p.required, name: p.name});
      input.value = state.values[p.name] ?? '';
      const guide = drawing.guides.get(p.name);
      const caption = (guide?.caption ?? humanize(p.name)) + unit;
      input.id = 'cat-param-' + p.name;
      input.setAttribute('aria-label', caption);
      const row = document.createElement('span'); row.className = 'dim-field-name';
      if (guide) {
        const badge = document.createElement('span'); badge.className = 'dim-badge';
        badge.setAttribute('aria-hidden', 'true'); badge.dataset.i18nSkip = ''; badge.textContent = guide.symbol; row.append(badge);
      }
      row.append(document.createTextNode(caption)); label.append(row, input);
      const increment = p.kind === 'loss_tangent' || p.name.includes('thickness') ? .001 : p.kind === 'relative_permittivity' ? .1 : .01;
      attachNumberControl(input, increment);
      if (p.nullable) {
        const auto = Object.assign(document.createElement('input'), {type: 'checkbox', checked: state.values[p.name] === null});
        const box = document.createElement('span'); box.className = 'cat-auto'; box.append(auto, document.createTextNode(' Automatic'));
        input.hidden = auto.checked; label.append(box);
        auto.addEventListener('change', () => { mark(p.name); input.hidden = auto.checked; state.values[p.name] = auto.checked ? null : (input.value || starter({...p, nullable: false}, state.template)); input.value = state.values[p.name] ?? ''; edited(p.name); });
      }
      input.addEventListener('input', () => { mark(p.name); state.values[p.name] = input.value; edited(p.name); });
      if (guide) {
        const help = document.createElement('small');
        help.className = 'dim-input-help'; help.id = input.id + '-help';
        help.textContent = guide.description; label.append(help);
        input.setAttribute('aria-describedby', help.id);
      }
      return label;
    });
    const optional = fields.filter((_, i) => e.parameters[i].nullable);
    $('cat-fields').replaceChildren(...fields.filter((_, i) => !e.parameters[i].nullable));
    $('cat-optional-fields').replaceChildren(...optional);
    selectDimension('');
    $('cat-optional').hidden = optional.length === 0;
    $('cat-optional').open = e.parameters.some(p => p.nullable && state.values[p.name] !== null);
  }
  function mark(name) { if (state.si) state.changed = [...new Set([...(state.changed ?? []), name])]; }
  function drawingMode(resolved) {
    $('cat-topology').hidden = resolved;
    $('cat-resolved').hidden = !resolved;
    // Both labels stay in the button (one hidden), so its width does not change with the view.
    $('cat-view-toggle').classList.toggle('resolved', resolved);
  }
  let geometryCurrent = false;
  function resetDrawing() {
    geometryCurrent = false;
    drawingMode(false);
  }
  $('cat-view-toggle').addEventListener('click', () => {
    const toResolved = $('cat-resolved').hidden;
    if (toResolved && !geometryCurrent) {
      call('catalog-document', reply => {
        show(reply, 'preview');
        say('Geometry checked by the engine; no field solve.', 'success');
      });
    } else {
      drawingMode(toResolved);
    }
  });
  function edited(name = selectedDimension) { resetDrawing(); if (name) selectDimension(name); ++generation; if (latest) { setStale(true); latest = null; } hideTools(); say('Inputs changed. Calculate to update the result.'); onEdit(); }
  // Search and study results describe the inputs they ran with; any edit removes them.
  let searchResult = null, studyResult = null, receiptResult = null;
  function hideTools() { searchResult = studyResult = null; $('cat-search-result').hidden = true; $('cat-study-result').hidden = true; }
  function options(select, names, blank) {
    select.replaceChildren(...(blank ? [Object.assign(document.createElement('option'), {value: '', textContent: 'None'})] : []),
      ...names.map(n => Object.assign(document.createElement('option'), {value: n, textContent: humanize(n) + (LENGTH_KINDS.has(entry().parameters.find(p => p.name === n)?.kind) ? ' · mm' : '')})));
  }
  function studyDefaults(i) {
    const name = $(`cat-study-var${i}`).value, value = Number(state.values[name]);
    $(`cat-study-low${i}`).value = name && Number.isFinite(value) ? String(Number((value * 0.9).toPrecision(6))) : '';
    $(`cat-study-high${i}`).value = name && Number.isFinite(value) ? String(Number((value * 1.1).toPrecision(6))) : '';
  }
  function renderTools() {
    const e = entry(), validated = e.search_variables.length > 0 || e.study_variables.length > 0;
    $('cat-tools-note').textContent = validated ? '' : 'Find a value and tolerance studies are not validated for this cross-section yet: only Calculate is available. They run for the cross-sections with a guided form and for the catalog templates validated so far.';
    options($('cat-search-variable'), e.search_variables); options($('cat-study-var1'), e.study_variables); options($('cat-study-var2'), e.study_variables, true);
    $('cat-study-var2').value = ''; studyDefaults(1); studyDefaults(2);
    lock(busy);
    hideTools();
  }
  async function resolved() {
    const reply = await transport.run(catalogRequest({...state, mesh: null}, entry(), 'catalog-document'));
    return reply.parameters;
  }
  function show(reply, kind) {
    drawSection($('cat-drawing'), reply.document);
    geometryCurrent = true;
    drawingMode(kind === 'preview' || !$('cat-resolved').hidden);
    if (kind !== 'analyze') return;
    const line = reply.line, e = entry(), rows = [];
    if (e.quantity === 'z_diff') rows.push(['Differential impedance', line.z_diff, 'Ω'], ['Common impedance', line.z_common, 'Ω']);
    else if (e.quantity === 'z_diff_forward') rows.push(['Forward differential (Ic = 0)', line.z_diff_forward, 'Ω']);
    else rows.push(['Characteristic impedance', line.z0, 'Ω'], ['Effective permittivity', line.eps_eff, '']);
    if (rows.some(([, v]) => !Number.isFinite(v))) throw new Error(line.scalar_summary_unavailable || 'The engine did not return the scalar impedance for this cross-section.');
    $('cat-metrics').replaceChildren(...rows.map(([name, value, unit]) => {
      const div = document.createElement('div'), span = document.createElement('span'), strong = document.createElement('strong');
      span.textContent = name; strong.textContent = `${value.toFixed(3)} ${unit}`.trim(); div.append(span, strong); return div;
    }));
    $('cat-details').textContent = JSON.stringify({engine: reply.engine, schema: reply.schema, template: reply.template, parameters: reply.parameters, mesh: reply.document.mesh, line}, null, 2);
    $('cat-result').hidden = false; setStale(false);
  }
  async function call(action, done) {
    if (busy) return;
    const version = ++generation;
    let request;
    try { request = catalogRequest(state, entry(), action); } catch (error) { say(error.message, 'error'); return; }
    lock(true); say(action === 'catalog-analyze' ? 'Calculating…' : 'Working…', 'busy');
    try {
      const reply = await transport.run(request);
      if (version !== generation) return;
      done(reply, request);
    } catch (error) { if (version === generation) reportError(error); }
    finally { if (version === generation) lock(false); else busy = false; }
  }
  function download(name, text) {
    const url = URL.createObjectURL(new Blob([text], {type: 'application/json'}));
    const a = document.createElement('a'); a.href = url; a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  $('cat-template').addEventListener('change', () => { state = newState(entries.get($('cat-template').value), state.schema === 'sipi.template-section/1' ? 'sipi.template-section/2' : state.schema); latest = null; $('cat-result').hidden = true; renderFields(); edited(); });
  $('cat-form').addEventListener('submit', event => { event.preventDefault(); call('catalog-analyze', (reply, request) => { show(reply, 'analyze'); latest = {request, reply}; say('Impedance calculated for the current inputs.', 'success'); }); });
  $('cat-save').addEventListener('click', () => call('catalog-document', reply => { download('sipi-cross-section.json', reply.document_text); say(`Design saved as ${reply.schema}. It holds inputs and the resolved mesh, not a result.`, 'success'); }));
  $('cat-export').addEventListener('click', () => { if (latest) download('sipi-cross-section-calculation.json', JSON.stringify(latest, null, 2)); });
  $('cat-open').addEventListener('click', () => $('cat-file').click());
  $('cat-file').addEventListener('change', async () => {
    const file = $('cat-file').files[0]; $('cat-file').value = ''; if (!file || busy) return;
    if (file.size > 200 * 1024) { say('Design files must be at most 200 KiB.', 'error'); return; }
    const version = ++generation; lock(true); say('Checking the design…', 'busy');
    try {
      const reply = await transport.run({action: 'catalog-open', text: await file.text()});
      if (version !== generation) return;
      apply(stateFromReply(reply, entries.get(reply.template), file.name)); show(reply, 'preview'); lock(false);
      say(`Opened ${file.name} (${reply.schema}). Calculate to produce a result.`, 'success'); onEdit();
    } catch (error) { if (version === generation) say(`Not opened: ${error.message} The current design is unchanged.`, 'error'); }
    finally { if (version === generation) lock(false); }
  });
  function load(next) {
    if (busy) throw new Error('Wait for the calculation to finish first.');
    apply(next);
  }
  function apply(next) {
    if (!entries.has(next.template)) throw new Error(`This engine has no template “${next.template}”.`);
    ++generation; state = structuredClone(next); latest = null;
    $('cat-result').hidden = true; setStale(false); resetDrawing(); renderFields();
    say('Design opened. Calculate to produce a result for it.');
  }
  // The catalog comes from the engine, so it is requested only when this view is first used.
  let ready = null;
  const ensure = () => ready ??= (async () => {
    if (!catalog) catalog = await transport.run({action: 'catalog'});
    entries = new Map(catalog.templates.map(e => [e.template, e]));
    library.populate(catalog.templates);
    $('cat-template').replaceChildren(...groupTemplates(catalog).map(([name, list]) => {
      const group = document.createElement('optgroup'); group.label = name;
      group.append(...list.map(e => Object.assign(document.createElement('option'), {value: e.template, textContent: humanize(e.template)})));
      return group;
    }));
    $('cat-count').textContent = `${catalog.templates.length} templates`;
    state ??= newState(entries.get('coupled_microstrip') ?? catalog.templates[0]);
    $('cat-form').hidden = false; renderFields(); say('Choose a cross-section, enter its dimensions, then calculate.');
    return catalog;
  })().catch(error => { ready = null; say(`The template catalog could not be loaded: ${error.message}`, 'error'); throw error; });
  async function tool(kind, build, done) {
    if (busy) return;
    const version = ++generation; let request;
    lock(true); say(kind === 'design' ? 'Searching, then checking a separate refined mesh…' : 'Running the study…', 'busy');
    if (kind === 'design') {
      searchResult = null;
      $('cat-search-result').hidden = true;
      $('cat-search-advice').hidden = true;
    }
    try {
      request = build(await resolved());
      if (version !== generation) return;
      const reply = await transport.run(request);
      if (version !== generation) return;
      done(reply, request);
    } catch (error) {
      if (version !== generation) return;
      const history = Array.isArray(error.history) ? `\n${JSON.stringify(error.history, null, 2)}` : '';
      const summary = kind === 'design' && meshLimitSummary(error.message, true);
      if (summary) say('The search stopped. See Find a value for details.', 'error');
      else reportError(error);
      if (kind === 'design' && (summary || history)) {
        $('cat-search-summary').textContent = summary || `Not found: ${error.message}`;
        $('cat-search-history').textContent = summary ? error.message + history : history.trim();
        $('cat-search-history').parentElement.open = false;
        $('cat-search-apply').hidden = true;
        $('cat-search-result').hidden = false;
      }
      // A failed refined check: the shift and the tolerance it needed, from the engine history.
      const advice = kind === 'design' ? refinementAdvice(error.history, request) : null;
      const variable = request?.design?.variable ?? 'width';
      $('cat-search-advice').hidden = !advice; $('cat-search-advice').textContent = advice ? adviceText(advice, LENGTH_KINDS.has(entry().parameters.find(p => p.name === variable)?.kind) ? 'mm' : '') : '';
    } finally { if (version === generation) lock(false); else busy = false; }
  }
  $('cat-search-form').addEventListener('submit', event => {
    event.preventDefault();
    const settings = {variable: $('cat-search-variable').value, target: Number($('cat-target').value), lower: Number($('cat-lower').value),
      upper: Number($('cat-upper').value), tolerance: Number($('cat-tolerance').value)};
    tool('design', parameters => searchRequest(entry(), parameters, state.mesh, settings), (reply, request) => {
      const d = reply.design, name = d.variable ?? 'width', value = d.parameter ?? d.width;
      searchResult = {request, reply, name, value};
      const shown = `${humanize(name)} ${displayValue(entry(), name, value)}${LENGTH_KINDS.has(entry().parameters.find(p => p.name === name)?.kind) ? ' mm' : ''}`;
      $('cat-search-summary').textContent = d.basis === 'refined'
        ? `${shown}: refined ${d.refined_impedance.toFixed(4)} Ω (target ${d.target} Ω), corrected on the refined mesh; search mesh ${d.impedance.toFixed(4)} Ω for reference. The refined result meets the requested tolerance.`
        : `${shown}: initial ${d.impedance.toFixed(4)} Ω, refined ${d.refined_impedance.toFixed(4)} Ω (target ${d.target} Ω). Both meet the requested tolerance.`;
      $('cat-search-history').textContent = JSON.stringify(d.history, null, 2); $('cat-search-apply').hidden = false; $('cat-search-result').hidden = false;
      say('Value found. Use it to update the design, then calculate.' + (retryNote(d) ? ' ' + retryNote(d) : ''), 'success');
    });
  });
  $('cat-search-apply').addEventListener('click', () => {
    if (!searchResult) return;
    const {name, value} = searchResult; state.values[name] = displayValue(entry(), name, value); mark(name);
    renderFields(); edited(); say(`${humanize(name)} set to the found value. Calculate to produce a result for it.`, 'success');
  });
  for (const i of [1, 2]) $(`cat-study-var${i}`).addEventListener('change', () => studyDefaults(i));
  $('cat-study-form').addEventListener('submit', event => {
    event.preventDefault();
    const variables = [1, 2].map(i => ({parameter: $(`cat-study-var${i}`).value, lower: Number($(`cat-study-low${i}`).value), upper: Number($(`cat-study-high${i}`).value)}));
    const settings = {mode: $('cat-study-mode').value, variables, points: Number($('cat-study-points').value), seed: Number($('cat-study-seed').value)};
    tool('study', parameters => studyRequest(entry(), parameters, state.mesh, settings), (reply, request) => {
      const s = reply.study, names = s.settings.variables.map(v => v.parameter);
      studyResult = {request, reply};
      $('cat-study-summary').textContent = s.summary
        ? `${s.rows.length} samples: ${s.summary.minimum.toFixed(3)} to ${s.summary.maximum.toFixed(3)} Ω, mean ${s.summary.mean.toFixed(3)} Ω, sample standard deviation ${s.summary.sample_std.toFixed(3)} Ω.`
        : `Incomplete: ${s.failed} of ${s.rows.length} samples failed, so no summary is given.`;
      $('cat-study-head').replaceChildren(...[...names.map(n => humanize(n)), quantityLabel(s.quantity) + ' · Ω', 'Status'].map(text => Object.assign(document.createElement('th'), {scope: 'col', textContent: text})));
      $('cat-study-rows').replaceChildren(...s.rows.map(row => {
        const tr = document.createElement('tr');
        tr.append(...[...names.map(n => displayValue(entry(), n, row.parameters[n])), row.status === 'complete' ? row.impedance.toFixed(4) : '—', row.status === 'complete' ? 'complete' : row.error]
          .map(text => Object.assign(document.createElement('td'), {textContent: String(text)})));
        return tr;
      }));
      $('cat-study-result').hidden = false;
      say(s.summary ? 'Study complete.' : 'Study incomplete: failed samples are kept and the summary is withheld.', s.summary ? 'success' : 'error');
    });
  });
  $('cat-study-export').addEventListener('click', () => { if (studyResult) download('sipi-cross-section-study.json', JSON.stringify(studyResult, null, 2)); });
  $('cat-receipt-open').addEventListener('click', () => $('cat-receipt-file').click());
  $('cat-receipt-file').addEventListener('change', async () => {
    const file = $('cat-receipt-file').files[0]; $('cat-receipt-file').value = ''; if (!file || busy) return;
    const version = ++generation; lock(true); say('Checking the receipt…', 'busy');
    try {
      const r = await transport.run({action: 'receipt-open', text: await file.text()});
      if (version !== generation) return;
      receiptResult = r;
      const design = r.result && Object.hasOwn(r.result, 'target') && Object.hasOwn(r.result, 'parameter');
      const name = r.input?.variable ?? 'width', sameTemplate = r.template === state.template && entries.get(r.template);
      const parts = [r.consistent ? 'Receipt consistent with its own input.' : 'Warning: the receipt does not match its own input or identity; do not rely on it.',
        `Status ${r.status}. Input ${r.input_schema}${r.template ? ` for ${humanize(r.template)}` : ''}.`,
        `A receipt does not record the engine that ran it; this page uses SIPI ${r.engine?.sipi ?? 'unknown'}.`];
      if (design && r.status === 'complete') parts.push(`${humanize(name)} ${sameTemplate ? displayValue(entry(), name, r.result.parameter) : r.result.parameter}: ${r.result.value.toFixed(4)} ${r.result.unit ?? ''}, refined ${r.result.refined_value.toFixed(4)} (target ${r.result.target}).`);
      else if (r.result?.summary) parts.push(`Study: ${r.result.rows.length} samples, ${r.result.summary.minimum.toFixed(3)} to ${r.result.summary.maximum.toFixed(3)} ${r.result.unit ?? ''}.`);
      else if (r.error) parts.push(`Error: ${r.error.message ?? JSON.stringify(r.error)}`);
      $('cat-receipt-summary').textContent = parts.join(' ');
      $('cat-receipt-apply').hidden = !(design && r.status === 'complete' && r.consistent && sameTemplate && state.values[name] !== undefined);
      $('cat-receipt-details').textContent = JSON.stringify({request_id: r.request_id, checks: r.checks, engine: r.engine, result: r.result, error: r.error}, null, 2);
      $('cat-receipt').hidden = false;
      say(`Opened ${file.name}.`, r.consistent ? 'success' : 'error');
    } catch (error) { if (version === generation) say(`Not opened: ${error.message}`, 'error'); }
    finally { if (version === generation) lock(false); else busy = false; }
  });
  $('cat-receipt-apply').addEventListener('click', () => {
    const r = receiptResult; if (!r) return;
    const name = r.input?.variable ?? 'width'; state.values[name] = displayValue(entry(), name, r.result.parameter); mark(name);
    renderFields(); edited(); say(`${humanize(name)} set from the computer's result. Calculate to produce a result here.`, 'success');
  });
  return {ensure, browse: () => library.open(), state: () => structuredClone(state), load, entry: name => entries.get(name),
    newDesign: () => newState(entries.get('coupled_microstrip') ?? catalog.templates[0]),
    documentRequest: s => catalogRequest(s, entries.get(s.template), 'catalog-document')};
}
