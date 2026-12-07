// Module 2, TDR/TDT: a saved sipi.tdr/1 document for a network of this module, run by the
// engine with the same receipt as `sipi run`. The page builds the document, draws the
// returned ρ(t) or transmitted step and Z(t) (with the optional layer-peeled profile), and
// shows the engine's notes in its own words. Every number comes from the engine.

import {dcOptionsHtml, chooseDc, dcChoiceText, dcNoteKind, DC_GUIDANCE} from './dc.js';

export const TDR_SCHEMA = 'sipi.tdr/1';
export const MIXED_PORTS = ['d_near', 'd_far', 'c_near', 'c_far'];

// The window must cover 1/Δf of the data (Δf: the frequency spacing); a shorter window
// wraps the response around. The suggestion rounds 1/Δf up to a whole nanosecond.
export function windowRule(frequencies) {
  if (!frequencies || frequencies.length < 2) return null;
  let spacing = Infinity;
  for (let k = 1; k < frequencies.length; k++) spacing = Math.min(spacing, frequencies[k] - frequencies[k - 1]);
  const minimum = 1 / spacing;
  return {spacing_hz: spacing, minimum_s: minimum, suggested_s: Math.ceil(minimum * 1e9 - 1e-9) * 1e-9, top_hz: frequencies.at(-1)};
}
export const dcMode = frequencies => frequencies?.length && frequencies[0] === 0 ? 'given' : 'extrapolate';

export function defaultState(frequencies) {
  const rule = windowRule(frequencies);
  return {kind: 'tdr', basis: 'single-ended', port: '', input_port: '', output_port: '',
    rise_ps: '30', dt_ps: '3', duration_ns: rule ? String(+(rule.suggested_s * 1e9).toPrecision(6)) : '10', pre_ns: '0.2',
    dc: 'auto', dc_fallback: dcMode(frequencies), band_taper: '0.1', distance: 'none', velocity: '1.5e8', eps_eff: '4',
    peel: false, peel_until_ns: '2', max_samples: String(2 ** 20), max_seconds: '30'};
}
// Ports the measurement can name: the network's own, or the mixed-mode ports of a 4-port.
export const measurementPorts = (basis, ports) => basis === 'mixed-mode' ? [...MIXED_PORTS] : [...ports];

const num = (text, what) => {
  const value = Number(String(text).trim());
  if (String(text).trim() === '' || !Number.isFinite(value)) throw new Error(`Enter a number for ${what}.`);
  return value;
};
// The sipi.tdr/1 document for a network object and the form state (display units → SI;
// dividing by 1e9 or 1e12 keeps values such as 0.2 ns exactly 2e-10 s).
export function tdrDocument(network, s) {
  if (!network) throw new Error('Choose a network of this module.');
  const measurement = s.kind === 'tdr' ? {kind: 'tdr', basis: s.basis, port: s.port}
    : {kind: 'tdt', basis: s.basis, input_port: s.input_port, output_port: s.output_port};
  const distance = s.distance === 'velocity' ? {velocity_m_per_s: num(s.velocity, 'the velocity')}
    : s.distance === 'eps_eff' ? {eps_eff: num(s.eps_eff, 'εeff')} : null;
  return {
    schema: TDR_SCHEMA, network, measurement,
    rise: {kind: 'gaussian', t20_80_s: num(s.rise_ps, 'the rise time') / 1e12},
    time_domain: {dt_s: num(s.dt_ps, 'the time step') / 1e12, duration_s: num(s.duration_ns, 'the window') / 1e9, pre_time_s: num(s.pre_ns, 'the time before the edge') / 1e9,
      dc: s.dc === 'auto' ? (s.dc_fallback ?? 'extrapolate') : s.dc, band_taper: num(s.band_taper, 'the band taper')},
    distance,
    budgets: {max_waveform_samples: Math.round(num(s.max_samples, 'the sample budget')), max_seconds: num(s.max_seconds, 'the time budget')},
    // Optional: absent unless used, so other documents keep their bytes.
    ...(s.kind === 'tdr' && s.peel ? {layer_peeling: {peel_until_s: num(s.peel_until_ns, 'the peeling end') / 1e9}} : {}),
  };
}
export function stateFromDocument(doc) {
  const g = v => String(Number(Number(v).toPrecision(12)));
  const m = doc.measurement, t = doc.time_domain;
  return {kind: m.kind, basis: m.basis, port: m.port ?? '', input_port: m.input_port ?? '', output_port: m.output_port ?? '',
    rise_ps: g(doc.rise.t20_80_s * 1e12), dt_ps: g(t.dt_s * 1e12), duration_ns: g(t.duration_s * 1e9), pre_ns: g(t.pre_time_s * 1e9),
    dc: t.dc, band_taper: g(t.band_taper),
    distance: doc.distance === null ? 'none' : 'velocity_m_per_s' in doc.distance ? 'velocity' : 'eps_eff',
    velocity: doc.distance?.velocity_m_per_s !== undefined ? g(doc.distance.velocity_m_per_s) : '1.5e8', eps_eff: doc.distance?.eps_eff !== undefined ? g(doc.distance.eps_eff) : '4',
    peel: Boolean(doc.layer_peeling), peel_until_ns: doc.layer_peeling ? g(doc.layer_peeling.peel_until_s * 1e9) : '2',
    max_samples: String(doc.budgets.max_waveform_samples), max_seconds: g(doc.budgets.max_seconds)};
}
// Default ports: the first port, and for TDT its far end (near:x → far:x, d_near → d_far).
export function defaultPorts(ports) {
  const first = ports[0];
  const far = first?.startsWith('near:') ? 'far:' + first.slice(5) : first === 'd_near' ? 'd_far' : ports.at(-1);
  return {port: first, input_port: first, output_port: ports.includes(far) ? far : ports.at(-1)};
}
// Port names of a saved network object, when it says them (Touchstone names, RLGC conductors).
export function networkPorts(network) {
  if (Array.isArray(network?.port_names)) return [...network.port_names];
  if (Array.isArray(network?.names)) return [...network.names.map(n => 'near:' + n), ...network.names.map(n => 'far:' + n)];
  return [];
}
// Cost for the device hand-off: time samples, peeling layers and field solves.
export const TDR_LIGHT_SAMPLES = 2 ** 17;
export function tdrCost(doc) {
  const t = doc?.time_domain;
  const samples = t ? t.duration_s / t.dt_s : Infinity;
  const layers = doc?.layer_peeling && t ? (doc.layer_peeling.peel_until_s + t.pre_time_s) / t.dt_s : 0;
  const fields = v => Array.isArray(v) ? v.some(fields) : v && typeof v === 'object' ? ['transmission-line', 'volume-line'].includes(v.kind) || Object.values(v).some(fields) : false;
  return fields(doc?.network) || samples > TDR_LIGHT_SAMPLES || layers > 4096 ? 'heavy' : 'light';
}
// Kind of an engine note, for a guidance line in the interface language.
export function noteKind(text) {
  if (/^Z\(t\) is a first-order reflection reading/.test(text)) return 'first-order';
  if (/^the layer-peeled profile assumes a lossless line/.test(text)) return 'peeled';
  // Causality first: its note also mentions a wrapped tail among the possible causes.
  if (/^precursor area fraction/.test(text)) return 'causality';
  if (/^sigma_max\(S\)/.test(text)) return 'passivity';
  if (/^window tail energy fraction|wrap/i.test(text)) return 'window';
  return dcNoteKind(text);
}
export const NOTE_GUIDANCE = {
  'first-order': 'First-order reading: Z(t) is exact up to the first discontinuity only; behind it, multiple reflections and path loss are not corrected.',
  peeled: 'Layer peeling: multiple reflections are removed for a lossless line; loss still reads as an impedance change.',
  window: 'Window: make it at least 1/Δf of the data, or the response wraps around.',
  passivity: 'Passivity: the sampled network gains energy at some frequency; nothing is repaired.',
  causality: 'Causality: the response arrives before t = 0; check the model or the data.',
  ...DC_GUIDANCE,
};

export function mountTdr(root, {transport, cancel, sources, plot, download}) {
  const field = (label, id, attrs = '') => `<label>${label}<input id="${id}" type="text" inputmode="decimal" autocomplete="off" ${attrs}></label>`;
  root.innerHTML = `<section class="panel tdr" id="tdr-panel" aria-labelledby="tdr-heading"><h2 id="tdr-heading">TDR and TDT</h2>
    <p class="hint">The engine forms the step response of an S entry (sipi.tdr/1): the reflection ρ(t) at a port with Z(t) = Zref·(1 + ρ)/(1 − ρ), or the transmitted step. The incident step has a Gaussian 20–80 % rise from a source matched to the port reference.</p>
    <p id="tdr-status" class="status" role="status" aria-live="polite">Add a network above, then calculate its TDR or TDT.</p>
    <div class="fields">
      <label>Network<select id="tdr-source"></select></label>
      <label>Measurement<select id="tdr-kind"><option value="tdr">TDR (reflection)</option><option value="tdt">TDT (transmission)</option></select></label>
      <label>Basis<select id="tdr-basis"><option value="single-ended">Single-ended</option><option value="mixed-mode">Mixed-mode</option></select></label>
      <label>Port<select id="tdr-port"></select></label><label>Input port<select id="tdr-in"></select></label><label>Output port<select id="tdr-out"></select></label>
      ${field('Rise time 20–80 % · ps', 'tdr-rise')}${field('Time step · ps', 'tdr-dt')}${field('Window · ns', 'tdr-duration')}${field('Before the edge · ns', 'tdr-pre')}
      <label>Low-frequency data<select id="tdr-dc">${dcOptionsHtml()}</select></label>
      ${field('Band taper', 'tdr-taper')}
      <label>Distance axis<select id="tdr-distance"><option value="none">None (time only)</option><option value="velocity">From a velocity</option><option value="eps_eff">From εeff</option></select></label>
      ${field('Velocity · m/s', 'tdr-velocity')}${field('εeff', 'tdr-eps')}
      <label><span><input id="tdr-peel" type="checkbox"> Layer-peeled profile</span></label>${field('Peel until · ns', 'tdr-peel-until')}
      ${field('Sample budget', 'tdr-max-samples')}${field('Time budget · s', 'tdr-max-seconds')}</div>
    <div id="tdr-dc-info" class="hint"></div>
    <p class="hint" id="tdr-window-help"></p>
    <p class="hint">Mixed-mode needs four ports in the order near +, near −, far +, far −; a differential profile then reads Zdiff (reference 2·Zref). Distance is x = v·t/2 for TDR and v·t for TDT, from the velocity or εeff you enter; nothing is estimated. Layer peeling (TDR only) removes multiple reflections for a lossless line.</p>
    <div class="files"><button id="tdr-run" class="primary" type="button">Calculate TDR/TDT</button><button id="tdr-cancel" type="button" disabled>Cancel calculation</button>
      <button id="tdr-save" type="button">Save TDR analysis</button><button id="tdr-open" type="button">Open TDR analysis or result…</button><button id="tdr-export" type="button" disabled>Export result</button>
      <input id="tdr-file" type="file" accept=".json,application/json" hidden></div>
    <div id="tdr-result" hidden>
      <p class="stale-note" id="tdr-stale" hidden>Out of date: the inputs changed after this calculation. Calculate again; it cannot be exported.</p>
      <p id="tdr-summary"></p>
      <div class="fields"><label>Horizontal axis<select id="tdr-axis"><option value="time">Time</option><option value="distance">Distance</option></select></label></div>
      <svg id="tdr-values" class="ch-plot" role="img" aria-label="Reflection or transmitted step"></svg>
      <svg id="tdr-impedance" class="ch-plot" role="img" aria-label="Impedance profile"></svg>
      <div id="tdr-notes" class="eye-warnings"></div></div></section>`;
  const $ = id => root.querySelector('#' + id);
  const say = (text, tone = '') => { const s = $('tdr-status'); s.textContent = text; s.classList.toggle('error', tone === 'error'); s.classList.toggle('busy', tone === 'busy'); s.classList.toggle('success', tone === 'success'); };
  const IDS = {kind: 'tdr-kind', basis: 'tdr-basis', port: 'tdr-port', input_port: 'tdr-in', output_port: 'tdr-out', rise_ps: 'tdr-rise', dt_ps: 'tdr-dt', duration_ns: 'tdr-duration',
    pre_ns: 'tdr-pre', dc: 'tdr-dc', band_taper: 'tdr-taper', distance: 'tdr-distance', velocity: 'tdr-velocity', eps_eff: 'tdr-eps', peel: 'tdr-peel', peel_until_ns: 'tdr-peel-until',
    max_samples: 'tdr-max-samples', max_seconds: 'tdr-max-seconds'};
  let saved = [], result = null, receiptText = '', busy = false, sourceId = '', pending = null;
  const all = () => [...sources(), ...saved];
  const chosen = () => all().find(s => s.id === $('tdr-source').value);
  function fillPorts(state) {
    const ports = measurementPorts($('tdr-basis').value, chosen()?.ports ?? []), defaults = defaultPorts(ports);
    for (const [id, key] of [['tdr-port', 'port'], ['tdr-in', 'input_port'], ['tdr-out', 'output_port']]) {
      const select = $(id), keep = state?.[key] || select.value;
      select.replaceChildren(...ports.map(p => Object.assign(document.createElement('option'), {value: p, textContent: p})));
      select.value = ports.includes(keep) ? keep : defaults[key] ?? '';
    }
  }
  function writeForm(state) {
    for (const [key, id] of Object.entries(IDS)) { if (['port', 'input_port', 'output_port'].includes(key)) continue; const el = $(id); if (el.type === 'checkbox') el.checked = Boolean(state[key]); else el.value = state[key]; }
    fillPorts(state); toggles(); windowHelp(); dcInfo(null);
  }
  function readForm() {
    return Object.fromEntries(Object.entries(IDS).map(([key, id]) => { const el = $(id); return [key, el.type === 'checkbox' ? el.checked : el.value]; }));
  }
  function toggles() {
    const off = (ids, on) => ids.forEach(id => { $(id).closest('label').classList.toggle('field-off', !on); $(id).disabled = busy || !on; });
    const reflection = $('tdr-kind').value === 'tdr';
    off(['tdr-port'], reflection); off(['tdr-in', 'tdr-out'], !reflection);
    off(['tdr-peel'], reflection); off(['tdr-peel-until'], reflection && $('tdr-peel').checked);
    off(['tdr-velocity'], $('tdr-distance').value === 'velocity'); off(['tdr-eps'], $('tdr-distance').value === 'eps_eff');
  }
  // The window rule beside the inputs: 1/Δf of the chosen data.
  function windowHelp() {
    const rule = windowRule(chosen()?.frequency_hz);
    const duration = Number($('tdr-duration').value) * 1e-9;
    $('tdr-window-help').textContent = rule
      ? `Data spacing ${(rule.spacing_hz / 1e6).toPrecision(4)} MHz up to ${(rule.top_hz / 1e9).toPrecision(4)} GHz: make the window at least 1/Δf = ${(rule.minimum_s * 1e9).toPrecision(4)} ns, or the response wraps around (measured: a 60 Ω line with 100 MHz data read 1.09 Ω low with a 4 ns window and within 5e-6 Ω with 10 ns).`
      : 'Make the window at least 1/Δf of the data, or the response wraps around.';
    $('tdr-window-help').classList.toggle('error', Boolean(rule && duration < rule.minimum_s * (1 - 1e-9)));
  }
  function selectSource() {
    const s = chosen(); sourceId = s?.id ?? '';
    if (s) writeForm({...defaultState(s.frequency_hz), ...(s.state ?? {})});
    stale(); controls();
  }
  function refresh() {
    const list = all(), keep = $('tdr-source').value;
    $('tdr-source').replaceChildren(...list.map(s => Object.assign(document.createElement('option'), {value: s.id, textContent: s.label})));
    if (list.some(s => s.id === keep)) $('tdr-source').value = keep;
    if ($('tdr-source').value !== sourceId) selectSource(); else controls();
  }
  function controls() {
    const ready = Boolean(chosen());
    for (const id of ['tdr-run', 'tdr-save']) $(id).disabled = busy || !ready;
    $('tdr-open').disabled = busy; $('tdr-cancel').disabled = !busy;
    $('tdr-export').disabled = busy || !receiptText || $('tdr-result').classList.contains('stale');
    for (const el of root.querySelectorAll('.fields input, .fields select')) if (el.id !== 'tdr-axis') el.disabled = busy;
    if (!busy) toggles();
  }
  function stale() {
    if (!result) return;
    $('tdr-result').classList.add('stale'); $('tdr-stale').hidden = false; $('tdr-export').disabled = true;
  }
  async function task(label, work) {
    if (busy) return;
    // Disabling the focused control would drop keyboard focus to the page: it moves to Cancel while
    // the task runs and returns afterwards, unless the user has moved it elsewhere.
    const from = root.contains(document.activeElement) ? document.activeElement : null;
    busy = true; controls(); say(label, 'busy');
    if (from) $('tdr-cancel').focus({preventScroll: true});
    try { await work(); }
    catch (error) { say(error.name === 'AbortError' ? 'Calculation cancelled. No result retained.' : error.message, 'error'); }
    finally { busy = false; controls();
      const now = document.activeElement;
      if (from?.isConnected && !from.disabled && (!now || now === document.body || now === $('tdr-cancel'))) from.focus({preventScroll: true});
    }
  }
  // Automatic low-frequency handling: the engine's rule for this network, shown with its reason.
  async function documentText() {
    const network = await chosen().network(), form = readForm();
    if (form.dc === 'auto') { const choice = await chooseDc(transport, network); dcInfo(choice); form.dc = choice.dc; } else dcInfo(null);
    return transport.run({action: 'tdr-document', document: tdrDocument(network, form)});
  }
  function dcInfo(choice) {
    const lines = [];
    if (choice) lines.push(Object.assign(document.createElement('p'), {textContent: dcChoiceText(choice)}));
    if (choice?.refused) {
      const original = Object.assign(document.createElement('p'), {textContent: choice.refused}); original.setAttribute('data-i18n-skip', ''); original.lang = 'en';
      lines.push(original, Object.assign(document.createElement('p'), {className: 'eye-guidance', textContent: DC_GUIDANCE['model-refused']}));
    }
    if (!choice && $('tdr-dc').value === 'auto') lines.push(Object.assign(document.createElement('p'), {textContent: 'Automatic: chosen by the engine’s rules when you calculate or save.'}));
    $('tdr-dc-info').replaceChildren(...lines);
  }
  function draw() {
    const r = result; if (!r) return;
    const byDistance = $('tdr-axis').value === 'distance' && r.distance_m;
    const x = byDistance ? r.distance_m.map(d => d * 1e3) : r.time_s.map(t => t * 1e9);
    const axis = {xLabel: byDistance ? 'Distance · mm' : 'Time · ns', xScale: 1};
    plot($('tdr-values'), [{name: r.kind === 'tdr' ? 'ρ(t)' : 'Transmitted step', x, y: r.values}], {yLabel: r.kind === 'tdr' ? 'ρ' : 'V/V', ...axis});
    $('tdr-impedance').hidden = !r.impedance_ohms;
    if (r.impedance_ohms) plot($('tdr-impedance'), [{name: 'Z(t), first-order', x, y: r.impedance_ohms},
      ...(r.peeled_impedance_ohms ? [{name: 'Layer-peeled Z', x, y: r.peeled_impedance_ohms}] : [])], {yLabel: 'Ω', ...axis});
  }
  function renderResult(r) {
    result = r; $('tdr-result').hidden = false; $('tdr-result').classList.remove('stale'); $('tdr-stale').hidden = true;
    $('tdr-summary').textContent = `${r.kind === 'tdr' ? 'TDR' : 'TDT'} · ${r.basis} · reference ${r.reference_ohms} Ω · rise ${(r.t20_80_s * 1e12).toPrecision(3)} ps · ${r.time_s.length} samples · data band ${(r.data_band_hz / 1e9).toPrecision(4)} GHz`;
    $('tdr-axis').querySelector('[value=distance]').disabled = !r.distance_m;
    if (!r.distance_m) $('tdr-axis').value = 'time';
    // Engine notes in the engine's words; a guidance line follows in the interface language.
    $('tdr-notes').replaceChildren(Object.assign(document.createElement('strong'), {textContent: 'Engine notes'}), ...r.notes.flatMap(n => {
      const original = Object.assign(document.createElement('p'), {textContent: n}); original.setAttribute('data-i18n-skip', ''); original.lang = 'en';
      const kind = noteKind(n);
      return kind ? [original, Object.assign(document.createElement('p'), {className: 'eye-guidance', textContent: NOTE_GUIDANCE[kind]})] : [original];
    }));
    draw(); controls();
  }
  // A saved document's network becomes a choice of its own, so it opens unchanged.
  function load(doc, label) {
    const m = doc.measurement, named = networkPorts(doc.network);
    const ports = named.length ? named : [m.port, m.input_port, m.output_port].filter(p => p && !MIXED_PORTS.includes(p));
    const entry = {id: `saved-${Date.now()}`, label: `${label} · ${doc.network.kind}`, ports, frequency_hz: doc.network.frequency_hz, state: stateFromDocument(doc), network: async () => doc.network};
    saved.push(entry); refresh(); $('tdr-source').value = entry.id; sourceId = entry.id;
    writeForm({...defaultState(entry.frequency_hz), ...entry.state});
  }

  $('tdr-source').addEventListener('change', selectSource);
  $('tdr-basis').addEventListener('change', () => { fillPorts(); stale(); });
  $('tdr-axis').addEventListener('change', draw);
  $('tdr-dc').addEventListener('change', () => dcInfo(null));
  for (const el of root.querySelectorAll('.fields input, .fields select'))
    if (!['tdr-source', 'tdr-basis', 'tdr-axis'].includes(el.id)) el.addEventListener(el.tagName === 'SELECT' || el.type === 'checkbox' ? 'change' : 'input', () => { stale(); toggles(); windowHelp(); });
  $('tdr-run').addEventListener('click', () => task('Calculating the step response in the engine…', async () => {
    const built = await documentText();
    const reply = await transport.run({action: 'tdr-run', text: built.document_text});
    const execution = reply.receipt.execution;
    if (execution.status !== 'complete') {
      result = null; receiptText = ''; $('tdr-result').hidden = true;
      throw new Error(execution.error?.type === 'TdrCancelled' ? `Stopped by the ${built.document.budgets.max_seconds} s time budget: ${execution.error.message}` : execution.error?.message ?? 'The TDR analysis did not complete.');
    }
    receiptText = reply.receipt_text; renderResult(execution.result);
    say(`${execution.result.kind === 'tdr' ? 'TDR' : 'TDT'} calculated: ${execution.result.time_s.length} samples.`, 'success');
  }));
  $('tdr-cancel').addEventListener('click', () => { cancel?.(); });
  $('tdr-save').addEventListener('click', () => task('Preparing the TDR analysis file…', async () => {
    const built = await documentText();
    download('sipi-tdr.json', built.document_text + '\n');
    say(built.controls.max_input_bytes > 262144
      ? `Saved sipi-tdr.json. It is larger than 256 KiB: run it with “sipi run FILE --max-input-bytes ${built.controls.max_input_bytes} --output result.json”.`
      : 'Saved sipi-tdr.json. Run it with “sipi run FILE --output result.json”.', 'success');
  }));
  $('tdr-export').addEventListener('click', () => { if (receiptText && !$('tdr-result').classList.contains('stale')) download('sipi-tdr-result.json', receiptText); });
  $('tdr-open').addEventListener('click', () => $('tdr-file').click());
  $('tdr-file').addEventListener('change', () => {
    const file = $('tdr-file').files[0]; $('tdr-file').value = ''; if (!file) return;
    task(`Reading ${file.name}…`, async () => {
      if (file.size > 12 * 1024 * 1024) throw new Error('TDR files must be at most 12 MiB.');
      const text = await file.text();
      const reply = await transport.run({action: 'tdr-open', text});
      load(reply.document, file.name);
      if (reply.kind === 'receipt') {
        if (reply.status !== 'complete') throw new Error(reply.error?.message ?? 'The receipt records a failed TDR analysis.');
        receiptText = reply.consistent ? text : '';
        renderResult(reply.result);
        say(reply.consistent ? `Opened ${file.name}: a result checked against its own input, not run again.`
          : 'Warning: the receipt does not match its own input or identity; do not rely on it.', reply.consistent ? 'success' : 'error');
      } else {
        result = null; receiptText = ''; $('tdr-result').hidden = true;
        say(`Opened ${file.name}. Calculate to run it.`, 'success');
      }
    });
  });
  writeForm(defaultState()); refresh();
  return {refresh};
}
