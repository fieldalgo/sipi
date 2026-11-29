// "Any cross-section" view of the impedance module: forms generated from the engine's
// catalog of registered templates (adapter action `catalog`). Calculations and files use
// the adapter's catalog-* actions; this file only builds requests and shows replies.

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
  const text = name.replace(/_/g, ' ').replace(/\beps r\b/, 'εr').replace(/\btan delta\b/, 'tan δ');
  return text.charAt(0).toUpperCase() + text.slice(1);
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
export function starter(parameter) {
  if (parameter.nullable) return null; // automatic (engine default)
  if (parameter.default !== null && parameter.default !== undefined) return String(LENGTH_KINDS.has(parameter.kind) ? Number((parameter.default * 1e3).toPrecision(12)) : parameter.default);
  if (Object.hasOwn(STARTERS, parameter.name)) return STARTERS[parameter.name];
  if (parameter.kind === 'relative_permittivity') return parameter.name.startsWith('coating') ? '3.5' : '4';
  if (parameter.kind === 'loss_tangent') return '0';
  return LENGTH_KINDS.has(parameter.kind) ? '0.1' : '1';
}
export function newState(entry, schema = 'sipi.template-section/2') {
  return {kind: 'catalog', template: entry.template, values: Object.fromEntries(entry.parameters.map(p => [p.name, starter(p)])),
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
  root.innerHTML = `<section class="panel catalog" aria-labelledby="cat-heading">
    <div class="panel-heading"><div><p class="eyebrow">ANY REGISTERED CROSS-SECTION</p><h2 id="cat-heading">Cross-section from the engine catalog</h2></div><span class="tag" id="cat-count"></span></div>
    <p id="cat-status" class="status" role="status" aria-live="polite">Loading the template catalog from the engine…</p>
    <form id="cat-form" hidden>
      <label class="structure-field">Cross-section<select id="cat-template"></select></label>
      <p id="cat-summary" class="hint"></p><p id="cat-quantity" class="hint"></p>
      <div class="fields" id="cat-fields"></div>
      <p class="hint">Lengths in mm. “Automatic” leaves the engine's own default (for boxes, the version-2 rule recorded in the saved design). Starting values are examples, not a supplier stack-up.</p>
      <div class="files"><button id="cat-calculate" class="primary" type="submit">Calculate impedance</button><button id="cat-preview" type="button">Check geometry</button><button id="cat-save" type="button">Save design</button><button id="cat-open" type="button">Open design</button><input id="cat-file" type="file" accept=".json,application/json" hidden></div>
    </form>
    <svg id="cat-drawing" class="cat-drawing" role="img" aria-label="Cross-section schematic" hidden></svg>
    <div id="cat-result" hidden><p class="stale-note" role="note" hidden>Out of date: this result does not match the current inputs. Calculate again to update it; it cannot be exported.</p>
      <div class="metrics" id="cat-metrics"></div>
      <p class="hint">Quasi-static, lossless line quantities of this cross-section; not a channel, loss or compliance result. Check mesh and box sensitivity separately.</p>
      <button id="cat-export" data-current-only type="button">Export calculation record</button>
      <details><summary>Calculation details &amp; resolved mesh</summary><pre id="cat-details"></pre></details></div>
  </section>`;
  const $ = id => root.querySelector('#' + id);
  const say = (text, tone = '') => { const s = $('cat-status'); s.textContent = text; s.classList.toggle('error', tone === 'error'); s.classList.toggle('busy', tone === 'busy'); s.classList.toggle('success', tone === 'success'); };
  const entry = () => entries.get(state.template);
  function setStale(on) { const r = $('cat-result'); r.classList.toggle('stale', on); r.querySelector('.stale-note').hidden = !on; $('cat-export').disabled = on; }
  function lock(on) { busy = on; for (const e of root.querySelectorAll('button, input, select')) e.disabled = on || (e.id === 'cat-export' && $('cat-result').classList.contains('stale')); }
  function renderFields() {
    const e = entry(); $('cat-template').value = state.template;
    $('cat-summary').textContent = e.summary; $('cat-quantity').textContent = `Result: ${quantityLabel(e.quantity)}.`;
    $('cat-fields').replaceChildren(...e.parameters.map(p => {
      const label = document.createElement('label'); label.dataset.parameter = p.name;
      const unit = LENGTH_KINDS.has(p.kind) ? ' · mm' : '';
      const input = Object.assign(document.createElement('input'), {type: 'number', step: 'any', required: p.required, name: p.name});
      input.value = state.values[p.name] ?? '';
      label.append(document.createTextNode(humanize(p.name) + unit), input);
      if (p.nullable) {
        const auto = Object.assign(document.createElement('input'), {type: 'checkbox', checked: state.values[p.name] === null});
        const box = document.createElement('span'); box.className = 'cat-auto'; box.append(auto, document.createTextNode(' Automatic'));
        input.hidden = auto.checked; label.append(box);
        auto.addEventListener('change', () => { mark(p.name); input.hidden = auto.checked; state.values[p.name] = auto.checked ? null : (input.value || starter({...p, nullable: false})); input.value = state.values[p.name] ?? ''; edited(); });
      }
      input.addEventListener('input', () => { mark(p.name); state.values[p.name] = input.value; edited(); });
      return label;
    }));
  }
  function mark(name) { if (state.si) state.changed = [...new Set([...(state.changed ?? []), name])]; }
  function edited() { ++generation; if (latest) { setStale(true); latest = null; } say('Inputs changed. Calculate to update the result.'); onEdit(); }
  function show(reply, kind) {
    drawSection($('cat-drawing'), reply.document); $('cat-drawing').hidden = false;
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
    } catch (error) { if (version === generation) say(error.message, 'error'); }
    finally { if (version === generation) lock(false); else busy = false; }
  }
  function download(name, text) {
    const url = URL.createObjectURL(new Blob([text], {type: 'application/json'}));
    const a = document.createElement('a'); a.href = url; a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  $('cat-template').addEventListener('change', () => { state = newState(entries.get($('cat-template').value), state.schema === 'sipi.template-section/1' ? 'sipi.template-section/2' : state.schema); latest = null; $('cat-result').hidden = true; $('cat-drawing').hidden = true; renderFields(); edited(); });
  $('cat-form').addEventListener('submit', event => { event.preventDefault(); call('catalog-analyze', (reply, request) => { show(reply, 'analyze'); latest = {request, reply}; say('Impedance calculated for the current inputs.', 'success'); }); });
  $('cat-preview').addEventListener('click', () => call('catalog-document', reply => { show(reply, 'preview'); say('Geometry checked by the engine; no field solve.', 'success'); }));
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
    $('cat-result').hidden = true; setStale(false); $('cat-drawing').hidden = true; renderFields();
    say('Design opened. Calculate to produce a result for it.');
  }
  // The catalog comes from the engine, so it is requested only when this view is first used.
  let ready = null;
  const ensure = () => ready ??= (async () => {
    if (!catalog) catalog = await transport.run({action: 'catalog'});
    entries = new Map(catalog.templates.map(e => [e.template, e]));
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
  return {ensure, state: () => structuredClone(state), load, entry: name => entries.get(name),
    newDesign: () => newState(entries.get('coupled_microstrip') ?? catalog.templates[0]),
    documentRequest: s => catalogRequest(s, entries.get(s.template), 'catalog-document')};
}
