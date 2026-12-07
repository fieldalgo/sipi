// Module 2, measured versus model: a saved sipi.network-comparison/1 document built from a
// measured Touchstone file and a model network of this module, run by the engine (the same
// receipt as `sipi run`). Port pairs, references, delays, frequency alignment, quantities
// and bands are explicit; the engine aligns, compares and summarises. Nothing is fitted,
// interpolated outside the data or extrapolated here.

export const COMPARISON_SCHEMA = 'sipi.network-comparison/1';
export const MIXED_PORTS = ['d_near', 'd_far', 'c_near', 'c_far'];
// Display units: delays in ps, the rest as the engine stores them.
export const KINDS = {
  magnitude_db: {label: 'Magnitude · dB', unit: 'dB', scale: 1},
  phase_deg: {label: 'Phase · degrees', unit: '°', scale: 1},
  complex: {label: 'Complex S · |ΔS|', unit: '|ΔS|', scale: 1},
  group_delay_s: {label: 'Group delay · ps', unit: 'ps', scale: 1e12},
};

// Pair model ports with measured ports by position (the user changes any pair).
export function defaultPairs(measuredPorts, modelPorts) {
  return modelPorts.map((model, i) => ({model, measured: measuredPorts[i] ?? measuredPorts[0], measured_ps: 0, model_ps: 0}));
}
// Ports the quantities can name: the model names in pair order, or the mixed-mode ports.
export function quantityPorts(basis, pairs) {
  return basis === 'mixed-mode' ? [...MIXED_PORTS] : pairs.map(p => p.model);
}
// Transmission from the first port to the second (or the far port), in dB and phase.
export function defaultQuantities(ports) {
  const input = ports[0], output = ports.length > 1 ? (ports.includes('d_far') ? 'd_far' : ports.find(p => /^far/.test(p)) ?? ports[1]) : ports[0];
  return [
    {name: `S(${output}, ${input}) dB`, kind: 'magnitude_db', output_port: output, input_port: input, limit: '', floor: ''},
    {name: `S(${output}, ${input}) phase`, kind: 'phase_deg', output_port: output, input_port: input, limit: '', floor: ''},
  ];
}
const number = (text, message) => {
  const value = Number(String(text).trim());
  if (String(text).trim() === '' || !Number.isFinite(value)) throw new Error(message);
  return value;
};
// The document for the engine. Values typed in display units are converted to SI here;
// the engine checks every field and refuses anything implicit.
export function comparisonDocument(state) {
  const {measured, model, provenance, pairs, reference, frequency, basis, quantities, bands} = state;
  if (!measured || !model) throw new Error('Choose a measured file and a model network.');
  if (!String(provenance.label ?? '').trim()) throw new Error('Enter a measurement label.');
  const prov = {label: provenance.label.trim()};
  for (const key of ['file_name', 'instrument', 'date', 'notes', 'sha256']) if (String(provenance[key] ?? '').trim()) prov[key] = key === 'notes' ? provenance[key] : String(provenance[key]).trim();
  const delays = pairs.some(p => Number(p.measured_ps) || Number(p.model_ps))
    ? {measured_s: pairs.map(p => number(p.measured_ps, 'Enter a number for each port delay.') * 1e-12), model_s: pairs.map(p => number(p.model_ps, 'Enter a number for each port delay.') * 1e-12)} : null;
  if (!quantities.length) throw new Error('Add at least one quantity.');
  return {
    schema: COMPARISON_SCHEMA,
    measured: {network: measured, provenance: prov},
    model,
    ports: pairs.map(p => ({measured: p.measured, model: p.model})),
    reference: reference.kind === 'renormalize' ? {kind: 'renormalize', reference_ohms: number(reference.ohms, 'Enter a number for the reference.')} : {kind: 'require-equal'},
    port_delay_s: delays,
    frequency: {...frequency},
    basis,
    quantities: quantities.map(q => {
      const scale = KINDS[q.kind].scale;
      const out = {name: q.name.trim(), kind: q.kind, output_port: q.output_port, input_port: q.input_port,
        limit: String(q.limit).trim() === '' ? null : number(q.limit, `Enter a number for the limit of ${q.name}.`) / scale};
      if (q.kind === 'group_delay_s') out.magnitude_floor = String(q.floor).trim() === '' ? 0 : number(q.floor, 'Enter a number for the magnitude floor.');
      return out;
    }),
    bands: bands.map(b => ({name: b.name.trim(), frequency_hz: [number(b.from_ghz, `Enter numbers for the band ${b.name}.`) * 1e9, number(b.to_ghz, `Enter numbers for the band ${b.name}.`) * 1e9]})),
  };
}
// Form values for a saved document (the inverse of comparisonDocument).
export function stateFromDocument(doc) {
  const delays = doc.port_delay_s;
  const fmt = v => String(Number(v.toPrecision(12)));
  return {
    measured: doc.measured.network, model: doc.model,
    provenance: {label: '', file_name: '', instrument: '', date: '', notes: '', sha256: '', ...doc.measured.provenance},
    pairs: doc.ports.map((p, i) => ({...p, measured_ps: delays ? fmt(delays.measured_s[i] * 1e12) : 0, model_ps: delays ? fmt(delays.model_s[i] * 1e12) : 0})),
    reference: doc.reference.kind === 'renormalize' ? {kind: 'renormalize', ohms: String(doc.reference.reference_ohms)} : {kind: 'require-equal', ohms: '50'},
    frequency: {...doc.frequency}, basis: doc.basis,
    quantities: doc.quantities.map(q => ({name: q.name, kind: q.kind, output_port: q.output_port, input_port: q.input_port,
      limit: q.limit === null ? '' : fmt(q.limit * KINDS[q.kind].scale), floor: q.magnitude_floor === undefined ? '' : String(q.magnitude_floor)})),
    bands: doc.bands.map(b => ({name: b.name, from_ghz: fmt(b.frequency_hz[0] / 1e9), to_ghz: fmt(b.frequency_hz[1] / 1e9)})),
  };
}
// Values of one result quantity for plotting (display units; null where undefined).
export function quantitySeries(q) {
  const scale = KINDS[q.kind].scale;
  const scaled = list => list.map(v => v === null ? null : v * scale);
  if (q.kind === 'complex') {
    const mag = part => part.real.map((r, i) => Math.hypot(r, part.imag[i]));
    return {values: [['Measured |S|', mag(q.measured)], ['Model |S|', mag(q.model)]], difference: q.abs_difference, unit: '|S|', diffUnit: '|ΔS|'};
  }
  return {values: [['Measured', scaled(q.measured)], ['Model', scaled(q.model)]], difference: scaled(q.difference), unit: KINDS[q.kind].unit, diffUnit: `Δ ${KINDS[q.kind].unit}`};
}
const show = (value, kind) => value === null || value === undefined ? '—' : (value * KINDS[kind].scale).toPrecision(4);

export function mountComparison(root, {transport, measuredOptions, modelOptions, plot, download}) {
  root.innerHTML = `<section class="panel" id="ch-compare" aria-labelledby="cmp-heading"><h2 id="cmp-heading">Measured vs model</h2>
    <p class="hint">Compares a measured Touchstone file with a model network through the engine (sipi.network-comparison/1). Port pairs, references, port delays and frequency alignment are explicit; nothing is fitted or extrapolated. Differences are model minus measured.</p>
    <div class="fields">
      <label>Measured<select id="cmp-measured"></select></label>
      <label>Model<select id="cmp-model"></select></label>
      <label>Measurement label<input id="cmp-label" type="text" maxlength="200" autocomplete="off"></label>
      <label>Instrument<input id="cmp-instrument" type="text" maxlength="200" autocomplete="off"></label>
      <label>Date<input id="cmp-date" type="text" maxlength="100" placeholder="YYYY-MM-DD" autocomplete="off"></label>
      <label>Notes<input id="cmp-notes" type="text" maxlength="4000" autocomplete="off"></label></div>
    <h3>Port pairs</h3>
    <div class="table-scroll"><table><thead><tr><th scope="col">Model port</th><th scope="col">Measured port</th><th scope="col">Measured delay · ps</th><th scope="col">Model delay · ps</th></tr></thead><tbody id="cmp-pairs"></tbody></table></div>
    <p class="hint">Every port of both networks is paired once. A port delay is removed from its side like a port extension: S_ij · exp(jω(τ_i + τ_j)).</p>
    <div class="fields">
      <label>References<select id="cmp-ref"><option value="require-equal">Must be equal</option><option value="renormalize">Change both to</option></select></label>
      <label>Reference · Ω<input id="cmp-ref-value" type="number" value="50" min="0" step="any"></label>
      <label>Frequency grid<select id="cmp-grid"><option value="model">Model samples</option><option value="measured">Measured samples</option></select></label>
      <label>Interpolation<select id="cmp-interp"><option value="none">None (exact samples)</option><option value="linear">Linear inside the data</option></select></label>
      <label>Grid points without data<select id="cmp-outside"><option value="reject">Refuse</option><option value="drop">Leave out</option></select></label>
      <label>Basis<select id="cmp-basis"><option value="single-ended">Single-ended</option><option value="mixed-mode">Mixed-mode</option></select></label></div>
    <h3>Quantities</h3><div id="cmp-quantities" class="cmp-rows"></div><button id="cmp-add-q" type="button">Add quantity</button>
    <p class="hint">A limit bounds |model − measured| at every aligned sample; leave it empty for no limit. Group delay needs a magnitude floor: samples where |S| is at or below it are undefined and left out.</p>
    <h3>Bands</h3><div id="cmp-bands" class="cmp-rows"></div><button id="cmp-add-band" type="button">Add band</button>
    <div class="files"><button id="cmp-run" class="primary" type="button">Compare</button><button id="cmp-save" type="button">Save comparison</button>
      <button id="cmp-open" type="button">Open comparison or result…</button><button id="cmp-export" type="button" disabled>Export result</button>
      <input id="cmp-file" type="file" accept=".json,application/json" hidden></div>
    <p id="cmp-status" class="status" role="status" aria-live="polite">Open a Touchstone file and add a model network, then compare.</p>
    <div id="cmp-result" hidden>
      <p class="stale-note" id="cmp-stale" hidden>Out of date: the inputs changed after this comparison. Compare again; it cannot be exported.</p>
      <p id="cmp-summary"></p>
      <div class="table-scroll"><table><thead><tr><th scope="col">Quantity</th><th scope="col">Max |Δ|</th><th scope="col">RMS Δ</th><th scope="col">At · GHz</th><th scope="col">Limit</th><th scope="col">Margin</th><th scope="col">Result</th><th scope="col">Samples</th></tr></thead><tbody id="cmp-rows"></tbody></table></div>
      <div id="cmp-band-box" hidden><h3>Band summaries</h3><div class="table-scroll"><table><thead><tr><th scope="col">Quantity</th><th scope="col">Band</th><th scope="col">GHz</th><th scope="col">Samples</th><th scope="col">Max |Δ|</th><th scope="col">RMS Δ</th></tr></thead><tbody id="cmp-band-rows"></tbody></table></div></div>
      <label>Plot<select id="cmp-plot-q"></select></label>
      <svg id="cmp-values" class="ch-plot" role="img" aria-label="Measured and model values"></svg>
      <svg id="cmp-diff" class="ch-plot" role="img" aria-label="Difference, model minus measured"></svg>
      <p id="cmp-notes-out" class="hint"></p></div></section>`;
  const $ = id => root.querySelector('#' + id);
  const say = (text, tone = '') => { const s = $('cmp-status'); s.textContent = text; s.classList.toggle('error', tone === 'error'); s.classList.toggle('busy', tone === 'busy'); s.classList.toggle('success', tone === 'success'); };
  let labelTyped = false, pairs = [], quantities = [], bands = [], saved = {measured: [], model: []}, result = null, receiptText = '', busy = false, sha = new Map();

  const options = () => ({measured: [...measuredOptions(), ...saved.measured], model: [...modelOptions(), ...saved.model]});
  const chosen = kind => options()[kind].find(o => o.id === $(`cmp-${kind}`).value);
  function fillSelect(select, list, keep) {
    select.replaceChildren(...list.map(o => Object.assign(document.createElement('option'), {value: o.id, textContent: o.label})));
    if (list.some(o => o.id === keep)) select.value = keep;
  }
  // Counts input edits, so a result computed from earlier inputs can be recognised when it arrives.
  let edits = 0, documentEdits = 0;
  function stale() {
    edits++;
    if (!result) return;
    $('cmp-result').classList.add('stale'); $('cmp-stale').hidden = false; $('cmp-export').disabled = true;
  }
  function portOptions(select, names, value) {
    select.replaceChildren(...names.map(n => Object.assign(document.createElement('option'), {value: n, textContent: n})));
    select.value = names.includes(value) ? value : names[0];
    return select.value;
  }
  function renderPairs() {
    const measuredPorts = chosen('measured')?.ports ?? [];
    $('cmp-pairs').replaceChildren(...pairs.map(p => {
      const tr = document.createElement('tr'), name = document.createElement('th'); name.scope = 'row'; name.textContent = p.model;
      const pick = document.createElement('select'); p.measured = portOptions(pick, measuredPorts, p.measured);
      pick.addEventListener('change', () => { p.measured = pick.value; stale(); });
      const cell = el => { const td = document.createElement('td'); td.append(el); return td; };
      const delay = key => { const input = Object.assign(document.createElement('input'), {type: 'number', step: 'any', value: p[key]}); input.addEventListener('input', () => { p[key] = input.value; stale(); }); return input; };
      tr.append(name, cell(pick), cell(delay('measured_ps')), cell(delay('model_ps')));
      return tr;
    }));
  }
  function renderQuantities() {
    const ports = quantityPorts($('cmp-basis').value, pairs);
    $('cmp-quantities').replaceChildren(...quantities.map((q, k) => {
      const row = document.createElement('div'); row.className = 'fields cmp-row';
      const field = (label, control) => { const l = document.createElement('label'); l.append(label, control); return l; };
      const text = (key, attrs = {}) => { const input = Object.assign(document.createElement('input'), {type: 'text', value: q[key], autocomplete: 'off', ...attrs}); input.addEventListener('input', () => { q[key] = input.value; stale(); }); return input; };
      const kind = document.createElement('select');
      kind.replaceChildren(...Object.entries(KINDS).map(([v, d]) => Object.assign(document.createElement('option'), {value: v, textContent: d.label})));
      kind.value = q.kind; kind.addEventListener('change', () => { q.kind = kind.value; stale(); renderQuantities(); });
      const out = document.createElement('select'), inp = document.createElement('select');
      q.output_port = portOptions(out, ports, q.output_port); q.input_port = portOptions(inp, ports, q.input_port);
      out.addEventListener('change', () => { q.output_port = out.value; stale(); }); inp.addEventListener('change', () => { q.input_port = inp.value; stale(); });
      const remove = Object.assign(document.createElement('button'), {type: 'button', textContent: 'Remove'});
      remove.addEventListener('click', () => { quantities.splice(k, 1); stale(); renderQuantities(); });
      row.append(field('Name', text('name', {maxLength: 200})), field('Compare', kind), field('Output port', out), field('Input port', inp),
        field(`Limit · ${KINDS[q.kind].unit}`, text('limit', {inputMode: 'decimal'})));
      if (q.kind === 'group_delay_s') row.append(field('Magnitude floor · |S|', text('floor', {inputMode: 'decimal', placeholder: '0'})));
      row.append(remove);
      return row;
    }));
  }
  function renderBands() {
    $('cmp-bands').replaceChildren(...bands.map((b, k) => {
      const row = document.createElement('div'); row.className = 'fields cmp-row';
      const field = (label, key) => { const l = document.createElement('label'), input = Object.assign(document.createElement('input'), {type: 'text', value: b[key], autocomplete: 'off'}); input.addEventListener('input', () => { b[key] = input.value; stale(); }); l.append(label, input); return l; };
      const remove = Object.assign(document.createElement('button'), {type: 'button', textContent: 'Remove'});
      remove.addEventListener('click', () => { bands.splice(k, 1); stale(); renderBands(); });
      row.append(field('Band name', 'name'), field('From · GHz', 'from_ghz'), field('To · GHz', 'to_ghz'), remove);
      return row;
    }));
  }
  // New measured/model choice: pairs by position and the default quantities.
  function resetPairs() {
    const m = chosen('measured'), d = chosen('model');
    pairs = m && d ? defaultPairs(m.ports, d.ports) : [];
    // The label follows the chosen file until the user types one.
    if (m && !labelTyped) $('cmp-label').value = m.label;
    quantities = pairs.length ? defaultQuantities(quantityPorts($('cmp-basis').value, pairs)) : [];
    renderPairs(); renderQuantities(); stale(); controls();
  }
  function controls() {
    const ready = Boolean(chosen('measured') && chosen('model'));
    $('cmp-run').disabled = busy || !ready; $('cmp-save').disabled = busy || !ready;
    $('cmp-open').disabled = busy; $('cmp-ref-value').disabled = busy || $('cmp-ref').value !== 'renormalize';
    $('cmp-export').disabled = busy || !receiptText || $('cmp-result').classList.contains('stale');
  }
  // Called by the channel module when its network list changes.
  function refresh() {
    const keep = {measured: $('cmp-measured').value, model: $('cmp-model').value}, all = options();
    fillSelect($('cmp-measured'), all.measured, keep.measured); fillSelect($('cmp-model'), all.model, keep.model);
    if ($('cmp-measured').value !== keep.measured || $('cmp-model').value !== keep.model) resetPairs(); else controls();
  }
  function state() {
    const m = chosen('measured'), d = chosen('model');
    return {measured: m?.network, model: d?.model,
      provenance: {label: $('cmp-label').value, instrument: $('cmp-instrument').value, date: $('cmp-date').value, notes: $('cmp-notes').value,
        file_name: m?.fileName ?? '', sha256: m ? sha.get(m.id) ?? m.sha256 ?? '' : ''},
      pairs, reference: {kind: $('cmp-ref').value, ohms: $('cmp-ref-value').value},
      frequency: {grid: $('cmp-grid').value, interpolation: $('cmp-interp').value, outside: $('cmp-outside').value},
      basis: $('cmp-basis').value, quantities, bands};
  }
  async function digest(m) {
    // SHA-256 of the Touchstone text as provenance; the engine checks it against the text.
    if (m.network.kind !== 'touchstone' || sha.has(m.id) || m.sha256 || !globalThis.crypto?.subtle) return;
    const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(m.network.text));
    sha.set(m.id, [...new Uint8Array(bytes)].map(b => b.toString(16).padStart(2, '0')).join(''));
  }
  async function task(label, work) {
    if (busy) return; busy = true; controls(); say(label, 'busy');
    try { await work(); } catch (error) { say(error.message, 'error'); }
    finally { busy = false; controls(); }
  }
  async function documentText() {
    const m = chosen('measured'); if (m) await digest(m);
    documentEdits = edits; // the inputs this document is built from
    return transport.run({action: 'comparison-document', document: comparisonDocument(state())});
  }
  function renderResult(record, {consistent = true, label = ''} = {}) {
    result = record; $('cmp-result').hidden = false; $('cmp-result').classList.remove('stale'); $('cmp-stale').hidden = true;
    const limited = record.quantities.filter(q => q.limit !== null).length;
    $('cmp-summary').textContent = `${record.passed === null ? 'No limits set' : record.passed ? `All ${limited} limits met` : 'Limits not met'} · ${record.frequency_hz.length} aligned samples, ${(record.frequency_hz[0] / 1e9).toPrecision(4)}–${(record.frequency_hz.at(-1) / 1e9).toPrecision(4)} GHz · ${record.basis} · reference ${[...new Set(record.reference_ohms)].join('/')} Ω${label ? ` · ${label}` : ''}`;
    $('cmp-summary').classList.toggle('error', record.passed === false || !consistent);
    const cells = values => { const tr = document.createElement('tr'); tr.append(...values.map((v, i) => Object.assign(document.createElement(i ? 'td' : 'th'), i ? {textContent: v} : {scope: 'row', textContent: v}))); return tr; };
    $('cmp-rows').replaceChildren(...record.quantities.map(q => cells([`${q.name} · S(${q.output_port}, ${q.input_port})`, `${show(q.max_abs_difference, q.kind)} ${KINDS[q.kind].unit}`,
      `${show(q.rms_difference, q.kind)} ${KINDS[q.kind].unit}`, (q.worst_frequency_hz / 1e9).toPrecision(5), q.limit === null ? '—' : `${show(q.limit, q.kind)} ${KINDS[q.kind].unit}`,
      q.minimum_margin === undefined ? '—' : `${show(q.minimum_margin, q.kind)} ${KINDS[q.kind].unit}`, q.passed === null ? 'No limit' : q.passed ? 'Within limit' : 'Exceeds limit',
      `${q.defined_samples} / ${record.frequency_hz.length}`])));
    const bandRows = record.quantities.flatMap(q => q.bands.map(b => cells([q.name, b.name, `${(b.frequency_hz[0] / 1e9).toPrecision(4)}–${(b.frequency_hz[1] / 1e9).toPrecision(4)}`, String(b.samples),
      `${show(b.max_abs_difference, q.kind)} ${KINDS[q.kind].unit}`, `${show(b.rms_difference, q.kind)} ${KINDS[q.kind].unit}`])));
    $('cmp-band-box').hidden = !bandRows.length; $('cmp-band-rows').replaceChildren(...bandRows);
    fillSelect($('cmp-plot-q'), record.quantities.map((q, i) => ({id: String(i), label: q.name})), $('cmp-plot-q').value);
    const d = record.diagnostics, diag = side => `largest singular value ${d[side].max_singular_value.toPrecision(6)} at ${(d[side].max_singular_value_frequency_hz / 1e9).toPrecision(4)} GHz, ${d[side].samples_with_singular_value_above_one} samples above one, largest |S − Sᵀ| ${d[side].max_reciprocity_residual.toPrecision(3)}`;
    const dropped = record.alignment.dropped_frequency_hz.length;
    const notes = [`Engine diagnostics, no tolerance applied: measured ${diag('measured')}; model ${diag('model')}.`,
      ...(dropped ? [`${dropped} grid frequencies had no data and were left out.`] : []),
      ...(record.quantities.some(q => q.undefined_frequency_hz?.length) ? ['Undefined group-delay samples are left out of summaries and plots.'] : []),
      'Coverage: aligned frequency samples only.'];
    // One element per sentence, so each is translated on its own.
    $('cmp-notes-out').replaceChildren(...notes.flatMap((text, i) => [...(i ? [' '] : []), Object.assign(document.createElement('span'), {textContent: text})]));
    drawResult(); controls();
  }
  function drawResult() {
    const q = result?.quantities[Number($('cmp-plot-q').value) || 0]; if (!q) return;
    const x = result.frequency_hz, s = quantitySeries(q);
    plot($('cmp-values'), s.values.map(([name, y]) => ({name, x, y})), {yLabel: s.unit});
    plot($('cmp-diff'), [{name: `${q.name}: model − measured`, x, y: s.difference}], {yLabel: s.diffUnit});
  }
  // A saved document's networks become choices of their own, so it opens unchanged.
  function load(doc, label) {
    const form = stateFromDocument(doc), stamp = Date.now();
    const measuredPorts = doc.ports.map(p => p.measured), modelPorts = doc.ports.map(p => p.model);
    const m = {id: `saved-m${stamp}`, label: `${form.provenance.label} (${label})`, network: form.measured, ports: measuredPorts,
      fileName: form.provenance.file_name, sha256: form.provenance.sha256};
    const d = {id: `saved-d${stamp}`, label: `${label} · ${doc.model.kind}`, model: form.model, ports: modelPorts};
    saved = {measured: [...saved.measured, m], model: [...saved.model, d]};
    const all = options();
    fillSelect($('cmp-measured'), all.measured, m.id); fillSelect($('cmp-model'), all.model, d.id);
    $('cmp-label').value = form.provenance.label; labelTyped = true; $('cmp-instrument').value = form.provenance.instrument;
    $('cmp-date').value = form.provenance.date; $('cmp-notes').value = form.provenance.notes;
    $('cmp-ref').value = form.reference.kind; $('cmp-ref-value').value = form.reference.ohms;
    $('cmp-grid').value = form.frequency.grid; $('cmp-interp').value = form.frequency.interpolation; $('cmp-outside').value = form.frequency.outside;
    $('cmp-basis').value = form.basis;
    pairs = form.pairs; quantities = form.quantities; bands = form.bands;
    renderPairs(); renderQuantities(); renderBands();
  }

  for (const id of ['cmp-measured', 'cmp-model']) $(id).addEventListener('change', resetPairs);
  $('cmp-basis').addEventListener('change', () => { quantities = pairs.length ? defaultQuantities(quantityPorts($('cmp-basis').value, pairs)) : []; renderQuantities(); stale(); });
  for (const id of ['cmp-ref', 'cmp-grid', 'cmp-interp', 'cmp-outside']) $(id).addEventListener('change', () => { stale(); controls(); });
  for (const id of ['cmp-ref-value', 'cmp-label', 'cmp-instrument', 'cmp-date', 'cmp-notes']) $(id).addEventListener('input', stale);
  $('cmp-label').addEventListener('input', () => { labelTyped = $('cmp-label').value.trim() !== ''; });
  $('cmp-add-q').addEventListener('click', () => {
    const ports = quantityPorts($('cmp-basis').value, pairs); if (!ports.length) return;
    quantities.push({name: `Quantity ${quantities.length + 1}`, kind: 'magnitude_db', output_port: ports.at(-1), input_port: ports[0], limit: '', floor: ''});
    renderQuantities(); stale();
  });
  $('cmp-add-band').addEventListener('click', () => { bands.push({name: `Band ${bands.length + 1}`, from_ghz: '0', to_ghz: '1'}); renderBands(); stale(); });
  $('cmp-plot-q').addEventListener('change', drawResult);
  $('cmp-run').addEventListener('click', () => task('Comparing in the engine…', async () => {
    const built = await documentText(), asked = documentEdits;
    const reply = await transport.run({action: 'comparison-run', text: built.document_text});
    const execution = reply.receipt.execution;
    if (execution.status !== 'complete') { result = null; receiptText = ''; $('cmp-result').hidden = true; throw new Error(execution.error?.message ?? 'The comparison did not complete.'); }
    receiptText = reply.receipt_text;
    renderResult(execution.result);
    // Inputs edited while the engine ran: the result is of the earlier inputs, so it stays out of date.
    if (edits !== asked) stale();
    say(`Compared ${execution.result.quantities.length} quantities at ${execution.result.frequency_hz.length} frequencies.`, 'success');
  }));
  $('cmp-save').addEventListener('click', () => task('Preparing the comparison file…', async () => {
    const built = await documentText();
    download('sipi-comparison.json', built.document_text + '\n');
    say(built.controls.max_input_bytes > 262144
      ? `Saved sipi-comparison.json. It is larger than 256 KiB: run it with “sipi run FILE --max-input-bytes ${built.controls.max_input_bytes} --output result.json”.`
      : 'Saved sipi-comparison.json. Run it with “sipi run FILE --output result.json”.', 'success');
  }));
  $('cmp-export').addEventListener('click', () => { if (receiptText && !$('cmp-result').classList.contains('stale')) download('sipi-comparison-result.json', receiptText); });
  $('cmp-open').addEventListener('click', () => $('cmp-file').click());
  $('cmp-file').addEventListener('change', () => {
    const file = $('cmp-file').files[0]; $('cmp-file').value = ''; if (!file) return;
    task(`Reading ${file.name}…`, async () => {
      if (file.size > 12 * 1024 * 1024) throw new Error('Comparison files must be at most 12 MiB.');
      const reply = await transport.run({action: 'comparison-open', text: await file.text()});
      load(reply.document, file.name);
      if (reply.kind === 'receipt') {
        if (reply.status !== 'complete') throw new Error(reply.error?.message ?? 'The receipt records a failed comparison.');
        receiptText = reply.consistent ? await file.text() : '';
        renderResult(reply.result, {consistent: reply.consistent, label: reply.consistent ? `result from ${file.name}` : 'receipt does not match its input'});
        say(reply.consistent ? `Opened ${file.name}: a result checked against its own input, not run again.`
          : 'Warning: the receipt does not match its own input or identity; do not rely on it.', reply.consistent ? 'success' : 'error');
      } else {
        result = null; receiptText = ''; $('cmp-result').hidden = true;
        say(`Opened ${file.name}. Compare to run it.`, 'success');
      }
    });
  });
  refresh(); renderBands();
  return {refresh, state};
}
