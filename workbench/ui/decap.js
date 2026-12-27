// Module 4, decoupling capacitor selection: a saved sipi.decap-selection/1 document (a
// target over a band, a regulator, plane capacitance and a small parts list) run by the
// engine with the same request as `sipi run`. The engine tries every combination; the page
// shows the chosen parts, |Z| against the target and the margin. Every number comes from
// the engine.

import {reconcile, formatFrequency, formatOhms} from './power.js';

export const DECAP_SCHEMA = 'sipi.decap-selection/1';

const g = v => String(Number(Number(v).toPrecision(12)));
const num = (text, what) => {
  const value = Number(String(text).trim());
  if (String(text).trim() === '' || !Number.isFinite(value)) throw new Error(`Enter a number for ${what}.`);
  return value;
};
const whole = (text, what) => {
  const value = num(text, what);
  if (!Number.isInteger(value)) throw new Error(`Enter a whole number for ${what}.`);
  return value;
};
const empty = text => String(text ?? '').trim() === '';
// value × 10^exponent as the nearest double to that decimal (0.1 µF gives 1e-7 exactly as
// written, where 0.1 / 1e6 would not): shift the exponent of the shortest decimal form.
export function scaled(value, exponent) {
  const [mantissa, power = '0'] = String(value).split('e');
  return Number(`${mantissa}e${Number(power) + exponent}`);
}

// A new document: the example of docs/packages/sipi/decap_selection.md, a 1.0 V rail with
// 3 % ripple and a 1.2 A step (25 mΩ) from 10 kHz to 20 MHz, four candidate parts.
export function defaultDecapState() {
  return {
    start_hz: '1e4', stop_hz: '2e7', points: '121', target_kind: 'constant', target_mohm: '25', table: '',
    vrm_r_mohm: '1', vrm_l_nh: '20', plane_nf: '5', max_parts: '12',
    parts: [
      {name: '100u', c_uf: '100', esr_mohm: '5', esl_nh: '1.5', mount_nh: '0.5', count: '4', cost: '0.30'},
      {name: '10u', c_uf: '10', esr_mohm: '3', esl_nh: '0.5', mount_nh: '0.4', count: '8', cost: '0.05'},
      {name: '1u', c_uf: '1', esr_mohm: '8', esl_nh: '0.4', mount_nh: '0.4', count: '8', cost: '0.02'},
      {name: '100n', c_uf: '0.1', esr_mohm: '20', esl_nh: '0.35', mount_nh: '0.4', count: '8', cost: '0.01'},
    ],
    fixed: [], source: null,
  };
}

// A target table: one "frequency_Hz, impedance_mΩ" pair per line.
export function parseTargetTable(text) {
  const rows = String(text).split('\n').map(l => l.trim()).filter(Boolean);
  return rows.map((line, k) => {
    const words = line.split(/[\s,;]+/);
    if (words.length !== 2) throw new Error(`Write target table line ${k + 1} as “frequency_Hz, impedance_mΩ”.`);
    return {frequency_hz: num(words[0], `target table line ${k + 1}`), impedance_ohms: scaled(num(words[1], `target table line ${k + 1}`), -3)};
  });
}
export const targetTableText = table => table.map(r => `${g(r.frequency_hz)}, ${g(scaled(r.impedance_ohms, 3))}`).join('\n');

function capacitor(row, what) {
  const name = String(row.name).trim();
  return {name, capacitance_f: scaled(num(row.c_uf, `the capacitance of ${what}`), -6), esr_ohms: scaled(num(row.esr_mohm, `the ESR of ${what}`), -3),
    esl_h: scaled(num(row.esl_nh, `the ESL of ${what}`), -9), mounting_inductance_h: scaled(num(row.mount_nh, `the mounting inductance of ${what}`), -9)};
}

// The sipi.decap-selection/1 document of the form state (display units → SI). Where the
// form still shows a saved value, the saved number itself is kept (as for sipi.pdn/1).
export function decapDocument(s) {
  const target = s.target_kind === 'table' ? {table: parseTargetTable(s.table)}
    : {impedance_ohms: scaled(num(s.target_mohm, 'the target impedance'), -3)};
  const vrm = empty(s.vrm_r_mohm) && empty(s.vrm_l_nh) ? null
    : {resistance_ohms: empty(s.vrm_r_mohm) ? 0 : scaled(num(s.vrm_r_mohm, 'the regulator resistance'), -3),
      inductance_h: empty(s.vrm_l_nh) ? 0 : scaled(num(s.vrm_l_nh, 'the regulator inductance'), -9)};
  const built = {
    schema: DECAP_SCHEMA,
    frequency: {start_hz: num(s.start_hz, 'the start frequency'), stop_hz: num(s.stop_hz, 'the stop frequency'), points: whole(s.points, 'the point count')},
    target, vrm, plane_capacitance_f: empty(s.plane_nf) ? 0 : scaled(num(s.plane_nf, 'the plane capacitance'), -9),
    fixed: s.fixed.map(row => ({...capacitor(row, `board part ${String(row.name).trim()}`), count: whole(row.count, `the count of board part ${String(row.name).trim()}`)})),
    parts: s.parts.map(row => ({...capacitor(row, `part ${String(row.name).trim()}`), max_count: whole(row.count, `the most of part ${String(row.name).trim()}`),
      cost: empty(row.cost) ? null : num(row.cost, `the cost of part ${String(row.name).trim()}`)})),
    search: {max_parts: whole(s.max_parts, 'the most parts')},
  };
  return s.source ? reconcile(built, s.source) : built;
}
function capacitorRow(entry) {
  return {name: entry.name, c_uf: g(scaled(entry.capacitance_f, 6)), esr_mohm: g(scaled(entry.esr_ohms, 3)), esl_nh: g(scaled(entry.esl_h, 9)), mount_nh: g(scaled(entry.mounting_inductance_h, 9))};
}
export function stateFromDecapDocument(doc) {
  const table = 'table' in doc.target;
  return {
    start_hz: g(doc.frequency.start_hz), stop_hz: g(doc.frequency.stop_hz), points: String(doc.frequency.points),
    target_kind: table ? 'table' : 'constant', target_mohm: table ? '' : g(scaled(doc.target.impedance_ohms, 3)), table: table ? targetTableText(doc.target.table) : '',
    vrm_r_mohm: doc.vrm ? g(scaled(doc.vrm.resistance_ohms, 3)) : '', vrm_l_nh: doc.vrm ? g(scaled(doc.vrm.inductance_h, 9)) : '',
    plane_nf: g(scaled(doc.plane_capacitance_f, 9)), max_parts: String(doc.search.max_parts),
    parts: doc.parts.map(p => ({...capacitorRow(p), count: String(p.max_count), cost: p.cost === null ? '' : g(p.cost)})),
    fixed: doc.fixed.map(p => ({...capacitorRow(p), count: String(p.count)})),
    source: structuredClone(doc),
  };
}

// The chosen combination (or the closest one) of a result, and its summary line.
export const chosen = r => r.selection ?? r.closest;
export function summaryText(r) {
  const c = chosen(r);
  const margin = c.margin === null ? 'margin infinite' : `margin ${c.margin.toFixed(3)} at ${formatFrequency(c.frequency_at_margin_hz)}`;
  const cost = c.cost === null ? '' : ` · cost ${c.cost.toFixed(2)}`;
  return r.status === 'selected'
    ? `Target met with ${c.parts} parts${cost} · ${margin} · ${r.combinations} combinations`
    : `No combination meets the target. Closest: ${c.parts} parts${cost} · ${margin} · ${r.combinations} combinations`;
}

const SVG = 'http://www.w3.org/2000/svg';
const node = (name, attrs, text) => {
  const e = document.createElementNS(SVG, name);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
};
// Log-log |Z| of the chosen combination with the target over the band.
export function drawImpedance(svg, frequency, impedance, target) {
  const W = 760, H = 320, L = 70, R = 12, T = 12, B = 40;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.replaceChildren();
  const ys = [...impedance, ...target].filter(v => v !== null && v > 0 && Number.isFinite(v));
  if (!frequency.length || !ys.length) return;
  const lx0 = Math.floor(Math.log10(frequency[0])), lx1 = Math.max(Math.ceil(Math.log10(frequency.at(-1))), lx0 + 1);
  const ly0 = Math.floor(Math.log10(Math.min(...ys))), ly1 = Math.max(Math.ceil(Math.log10(Math.max(...ys))), ly0 + 1);
  const X = f => L + (Math.log10(f) - lx0) / (lx1 - lx0) * (W - L - R), Y = v => T + (ly1 - Math.log10(v)) / (ly1 - ly0) * (H - T - B);
  svg.append(node('rect', {x: L, y: T, width: W - L - R, height: H - T - B, class: 'plot-frame'}));
  for (let e = lx0; e <= lx1; e++) {
    svg.append(node('line', {x1: X(10 ** e), x2: X(10 ** e), y1: T, y2: H - B, class: 'plot-grid'}));
    svg.append(node('text', {x: X(10 ** e), y: H - B + 16, class: 'plot-tick', 'text-anchor': 'middle'}, formatFrequency(10 ** e)));
  }
  for (let e = ly0; e <= ly1; e++) {
    svg.append(node('line', {x1: L, x2: W - R, y1: Y(10 ** e), y2: Y(10 ** e), class: 'plot-grid'}));
    svg.append(node('text', {x: L - 6, y: Y(10 ** e) + 4, class: 'plot-tick', 'text-anchor': 'end'}, formatOhms(10 ** e)));
  }
  svg.append(node('text', {x: (L + W - R) / 2, y: H - 6, class: 'plot-label', 'text-anchor': 'middle'}, 'Frequency'));
  svg.append(node('text', {x: 14, y: T + (H - T - B) / 2, class: 'plot-label', transform: `rotate(-90 14 ${T + (H - T - B) / 2})`, 'text-anchor': 'middle'}, '|Z|'));
  const line = values => frequency.map((f, k) => values[k] > 0 && Number.isFinite(values[k]) ? `${X(f).toFixed(2)},${Y(values[k]).toFixed(2)}` : null).filter(Boolean).join(' ');
  svg.append(node('polyline', {points: line(target), fill: 'none', stroke: '#b91c1c', 'stroke-width': 2, 'stroke-dasharray': '6 4', class: 'pi-target-line'}));
  svg.append(node('polyline', {points: line(impedance), fill: 'none', stroke: '#1f6feb', 'stroke-width': 2, class: 'decap-impedance'}));
  svg.append(node('text', {x: L + 8, y: T + 16, fill: '#1f6feb', class: 'plot-legend'}, '|Z| of the chosen parts'));
  svg.append(node('text', {x: L + 8, y: T + 32, fill: '#b91c1c', class: 'plot-legend'}, 'Target'));
}

const COLUMNS = [['name', 'Name'], ['c_uf', 'C · µF'], ['esr_mohm', 'ESR · mΩ'], ['esl_nh', 'ESL · nH'], ['mount_nh', 'Mounting L · nH']];
const PART_COLUMNS = [...COLUMNS, ['count', 'Most placed'], ['cost', 'Cost each (empty: none)']];
const FIXED_COLUMNS = [...COLUMNS, ['count', 'Count']];
const head = columns => `<tr>${columns.map(([, t]) => `<th scope="col">${t}</th>`).join('')}<th scope="col"><span class="visually-hidden">Remove</span></th></tr>`;

export function mountDecap(root, {transport, cancel, download}) {
  const field = (label, id) => `<label>${label}<input id="${id}" type="text" inputmode="decimal" autocomplete="off"></label>`;
  root.innerHTML = `<section class="power" id="decap-panel" aria-labelledby="decap-heading">
    <h2 id="decap-heading" class="analysis-title">Decoupling capacitor selection</h2>
    <p class="hint">The engine tries every combination of the candidate parts on one lumped node with the regulator and the plane capacitance, and keeps the one that holds |Z| at or below the target at every frequency sample: fewest parts, then lowest cost, then the largest headroom (sipi.decap-selection/1, experimental). Placement, via inductance and plane spreading inductance are not modelled. Every number comes from the engine.</p>
    <h3>Band and target</h3>
    <div class="fields">
      ${field('Start · Hz', 'decap-start')}${field('Stop · Hz', 'decap-stop')}${field('Points (log-spaced)', 'decap-points')}
      <label>Target<select id="decap-target-kind"><option value="constant">One value</option><option value="table">Table over frequency</option></select></label>
      ${field('Target impedance · mΩ', 'decap-target')}
      <label class="wide" id="decap-table-label">Target table · one “frequency_Hz, impedance_mΩ” per line, interpolated in log f and log Z<textarea id="decap-table" rows="3" spellcheck="false"></textarea></label></div>
    <h3>Regulator and planes</h3>
    <div class="fields">${field('Regulator resistance · mΩ (both empty: no regulator)', 'decap-vrm-r')}${field('Regulator inductance · nH', 'decap-vrm-l')}${field('Plane capacitance · nF', 'decap-plane')}</div>
    <h3>Candidate parts</h3>
    <div class="table-scroll"><table class="decap-parts"><thead>${head(PART_COLUMNS)}</thead><tbody id="decap-rows"></tbody></table></div>
    <div class="files"><button id="decap-add" type="button">Add part</button></div>
    <div class="fields">${field('Most parts in a combination', 'decap-max')}</div>
    <p class="hint">Give a cost for every part or for none. A search holds at most 16 parts and 1,000,000 combinations; the engine refuses a larger one before calculating.</p>
    <details class="analysis-advanced"><summary>Capacitors already on the board</summary>
      <div class="table-scroll"><table class="decap-fixed"><thead>${head(FIXED_COLUMNS)}</thead><tbody id="decap-fixed-rows"></tbody></table></div>
      <div class="files"><button id="decap-add-fixed" type="button">Add board capacitor</button></div></details>
    <div class="files"><button id="decap-run" class="primary" type="button">Select capacitors</button><button id="decap-cancel" type="button" disabled>Cancel calculation</button></div>
    <p id="decap-status" class="status" role="status" aria-live="polite">Enter the target and the candidate parts, then select.</p>
    <details class="analysis-advanced"><summary>Decap selection files</summary><div class="files"><button id="decap-save" type="button">Save decap selection</button><button id="decap-open" type="button">Open decap selection or result…</button><button id="decap-export" type="button" disabled>Export result</button>
      <input id="decap-file" type="file" accept=".json,application/json" hidden></div></details>
    <div id="decap-result" class="panel" hidden>
      <p class="stale-note" id="decap-stale" hidden>Out of date: the inputs changed after this calculation. Calculate again; it cannot be exported.</p>
      <p id="decap-summary"></p>
      <div class="table-scroll"><table class="decap-results"><thead><tr><th scope="col">Part</th><th scope="col">Count</th></tr></thead><tbody id="decap-result-rows"></tbody></table></div>
      <svg id="decap-plot" class="ch-plot" role="img" aria-label="Impedance of the chosen parts against the target"></svg>
    </div></section>`;
  const $ = id => root.querySelector('#' + id);
  const say = (text, tone = '') => { const s = $('decap-status'); s.textContent = text; s.classList.toggle('error', tone === 'error'); s.classList.toggle('busy', tone === 'busy'); s.classList.toggle('success', tone === 'success'); };
  const IDS = {start_hz: 'decap-start', stop_hz: 'decap-stop', points: 'decap-points', target_kind: 'decap-target-kind', target_mohm: 'decap-target', table: 'decap-table',
    vrm_r_mohm: 'decap-vrm-r', vrm_l_nh: 'decap-vrm-l', plane_nf: 'decap-plane', max_parts: 'decap-max'};
  const TABLES = [['parts', 'decap-rows', PART_COLUMNS, 'part'], ['fixed', 'decap-fixed-rows', FIXED_COLUMNS, 'board capacitor']];
  let state = defaultDecapState(), receiptText = '', busy = false, shown = false;

  function rowElement(row, index, columns, what) {
    const tr = document.createElement('tr'); tr.dataset.index = String(index);
    for (const [key, label] of columns) {
      const el = Object.assign(document.createElement('input'), {type: 'text', autocomplete: 'off', value: row[key] ?? '', className: 'decap-' + key});
      el.ariaLabel = `${label} of ${what} ${index + 1}`;
      const td = document.createElement('td'); td.append(el); tr.append(td);
    }
    const remove = Object.assign(document.createElement('button'), {type: 'button', className: 'decap-remove', textContent: 'Remove'}); remove.ariaLabel = `Remove ${what} ${index + 1}`;
    const td = document.createElement('td'); td.append(remove); tr.append(td);
    return tr;
  }
  const renderRows = () => { for (const [key, body, columns, what] of TABLES) $(body).replaceChildren(...state[key].map((row, k) => rowElement(row, k, columns, what))); };
  function readRows() {
    for (const [key, body] of TABLES) for (const tr of $(body).children) {
      const row = state[key][Number(tr.dataset.index)];
      for (const el of tr.querySelectorAll('input')) row[el.className.replace(/^decap-/, '')] = el.value;
    }
  }
  function showTarget() {
    const table = $('decap-target-kind').value === 'table';
    $('decap-target').closest('label').hidden = table; $('decap-table-label').hidden = !table;
  }
  function writeForm(s) {
    state = structuredClone(s);
    for (const [key, id] of Object.entries(IDS)) $(id).value = state[key];
    renderRows(); showTarget(); controls();
  }
  function readForm() {
    readRows();
    for (const [key, id] of Object.entries(IDS)) state[key] = $(id).value;
    return state;
  }
  function controls() {
    for (const el of root.querySelectorAll('input, select, textarea, #decap-add, #decap-add-fixed, #decap-run, #decap-save, #decap-open, .decap-remove')) el.disabled = busy;
    $('decap-cancel').disabled = !busy;
    $('decap-export').disabled = busy || !receiptText || $('decap-result').classList.contains('stale');
  }
  function stale() {
    if (!shown) return;
    $('decap-result').classList.add('stale'); $('decap-stale').hidden = false; $('decap-export').disabled = true;
  }
  async function task(label, work) {
    if (busy) return;
    const from = root.contains(document.activeElement) ? document.activeElement : null;
    busy = true; controls(); say(label, 'busy');
    if (from) $('decap-cancel').focus({preventScroll: true});
    try { await work(); }
    catch (error) { say(error.name === 'AbortError' ? 'Calculation cancelled. No result retained.' : error.message, 'error'); }
    finally {
      busy = false; controls();
      const now = document.activeElement;
      if (from?.isConnected && !from.disabled && (!now || now === document.body || now === $('decap-cancel'))) from.focus({preventScroll: true});
    }
  }
  function clearResult() { shown = false; receiptText = ''; $('decap-result').hidden = true; }
  function renderResult(r) {
    shown = true; $('decap-result').hidden = false; $('decap-result').classList.remove('stale'); $('decap-stale').hidden = true;
    $('decap-summary').textContent = summaryText(r);
    $('decap-result-rows').replaceChildren(...chosen(r).counts.map(c => {
      const tr = document.createElement('tr');
      const name = Object.assign(document.createElement('td'), {textContent: c.name}); name.setAttribute('data-i18n-skip', '');
      tr.append(name, Object.assign(document.createElement('td'), {textContent: String(c.count)}));
      return tr;
    }));
    drawImpedance($('decap-plot'), r.frequency_hz, chosen(r).impedance_ohms, r.target_ohms);
    controls();
  }
  const documentText = () => transport.run({action: 'decap-document', document: decapDocument(readForm())});

  for (const [key, body, , ] of TABLES) {
    $(body).addEventListener('input', () => { readRows(); stale(); });
    $(body).addEventListener('click', event => {
      if (!event.target.classList.contains('decap-remove')) return;
      readRows(); state[key].splice(Number(event.target.closest('tr').dataset.index), 1); renderRows(); controls(); stale();
    });
  }
  $('decap-add').addEventListener('click', () => {
    readRows(); state.parts.push({name: `part${state.parts.length + 1}`, c_uf: '1', esr_mohm: '10', esl_nh: '0.5', mount_nh: '0.4', count: '4', cost: state.parts.some(p => !empty(p.cost)) ? '0.01' : ''});
    renderRows(); controls(); stale();
  });
  $('decap-add-fixed').addEventListener('click', () => {
    readRows(); state.fixed.push({name: `board${state.fixed.length + 1}`, c_uf: '10', esr_mohm: '5', esl_nh: '0.5', mount_nh: '0.4', count: '1'});
    renderRows(); controls(); stale();
  });
  for (const id of Object.values(IDS)) $(id).addEventListener($(id).tagName === 'SELECT' ? 'change' : 'input', () => { readForm(); showTarget(); stale(); });
  $('decap-run').addEventListener('click', () => task('Trying every combination in the engine…', async () => {
    const built = await documentText();
    const reply = await transport.run({action: 'decap-run', text: built.document_text});
    const execution = reply.receipt.execution;
    if (execution.status !== 'complete') { clearResult(); throw new Error(execution.error?.message ?? 'The decap selection did not complete.'); }
    receiptText = reply.receipt_text; renderResult(execution.result);
    say(execution.result.status === 'selected' ? 'Calculated.' : 'Calculated: no combination meets the target.', execution.result.status === 'selected' ? 'success' : '');
  }));
  $('decap-cancel').addEventListener('click', () => { cancel?.(); });
  $('decap-save').addEventListener('click', () => task('Preparing the decap selection file…', async () => {
    const built = await documentText();
    download('sipi-decap-selection.json', built.document_text + '\n');
    say('Saved sipi-decap-selection.json. Run it with “sipi run FILE --output result.json”.', 'success');
  }));
  $('decap-export').addEventListener('click', () => { if (receiptText && !$('decap-result').classList.contains('stale')) download('sipi-decap-selection-result.json', receiptText); });
  $('decap-open').addEventListener('click', () => $('decap-file').click());
  $('decap-file').addEventListener('change', () => {
    const file = $('decap-file').files[0]; $('decap-file').value = ''; if (!file) return;
    task(`Reading ${file.name}…`, async () => {
      if (file.size > 12 * 1024 * 1024) throw new Error('Decap selection files must be at most 12 MiB.');
      const text = await file.text();
      const reply = await transport.run({action: 'decap-open', text});
      writeForm(stateFromDecapDocument(reply.document));
      if (reply.kind === 'receipt') {
        if (reply.status !== 'complete') { clearResult(); throw new Error(reply.error?.message ?? 'The receipt records a failed decap selection.'); }
        renderResult(reply.result);
        receiptText = reply.consistent ? text : ''; controls();
        say(reply.consistent ? `Opened ${file.name}: a result checked against its own input, not run again.`
          : 'Warning: the receipt does not match its own input or identity; do not rely on it.', reply.consistent ? 'success' : 'error');
      } else {
        clearResult();
        say(`Opened ${file.name}. Calculate to run it.`, 'success');
      }
    });
  });
  writeForm(defaultDecapState());
  return {state: () => readForm()};
}
