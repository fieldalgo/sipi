// Module 4, DC voltage drop: a saved sipi.ir-drop/1 document (one copper plane, its
// sources and sinks) or, with other layers, vias or a load's return, a sipi.ir-drop/2
// document (copper layers joined by vias), run by the engine with the same request as
// `sipi run`. The page builds the document, draws the engine's drop map and lists every
// terminal's contact voltages, drop and resistance, and every via's current. Every number
// comes from the engine.

import {parseShape, parseHoles, shapeText, reconcile} from './power.js';

export const IR_DROP_SCHEMA = 'sipi.ir-drop/1';
export const IR_DROP_STACK_SCHEMA = 'sipi.ir-drop/2';

const g = v => String(Number(Number(v).toPrecision(12)));
const num = (text, what) => {
  const value = Number(String(text).trim());
  if (String(text).trim() === '' || !Number.isFinite(value)) throw new Error(`Enter a number for ${what}.`);
  return value;
};
const optional = (text, what) => String(text ?? '').trim() === '' ? null : num(text, what);

// A new document: the plane of the engine's guide (docs/power-plane-drop.md), a 60 × 40 mm
// plane of 35 µm copper with a slot, a 1 V regulator and two loads, with the drop map.
export function defaultIrDropState() {
  return {
    outline: '0, 0\n60, 0\n60, 40\n0, 40', holes: 'rect 25 10 32 32', thickness_um: '35', conductivity: '5.8e7',
    terminals: [
      {name: 'vrm', role: 'source', contact: 'circle 6 6 2 32', value: '1'},
      {name: 'cpu', role: 'sink', contact: 'circle 48 26 3 32', value: '10'},
      {name: 'mem', role: 'sink', contact: 'circle 50 8 1.5 32', value: '3'},
    ],
    edge_mm: '', far_mm: '', grade: '0.2', min_angle: '28', field: true, source: null,
    // Several layers (sipi.ir-drop/2): the plane above is the first layer.
    plane_name: 'top', plane_z_mm: '0', layers: [], vias: [],
  };
}
// Another copper layer; an empty outline is the first layer's.
export const newLayer = k => ({name: `layer${k + 2}`, z_mm: String(0.2 * (k + 1)), thickness_um: '35', conductivity: '5.8e7', outline: '', holes: ''});
// A via between layers ("top, layer2"), a barrel of drill (mm) and plating (µm), or given
// segment resistances (mΩ, one per neighbouring pair of layers, comma-separated).
export const newVia = (k, layers) => ({name: `v${k + 1}`, contact: 'circle 40 20 0.15 32', layers: layers.join(', '), drill_mm: '0.3', plating_um: '25', r_mohm: '', sigma: '5.8e7'});
// Does the form need sipi.ir-drop/2?
export const isStack = s => s.layers.length > 0 || s.vias.length > 0 || s.terminals.some(t => t.role === 'sink' && String(t.ret ?? '').trim() !== '')
  || s.terminals.some(t => String(t.layer ?? '').trim() !== '' && String(t.layer).trim() !== String(s.plane_name).trim());

// A terminal contact in millimetres: a hole (circle, rect, polygon, as for the plane
// outline), "edge x0 y0 x1 y1" (a straight piece of the outline) or "outline".
export function contactShape(text, name) {
  const words = String(text).trim().split(/[\s,]+/);
  const what = `contact of ${name}`;
  if (words.length === 1 && words[0] === 'outline') return {outline: true};
  if (words[0] === 'edge') {
    if (words.length !== 5) throw new Error(`Write the ${what} as “edge x0 y0 x1 y1”.`);
    const [x0, y0, x1, y1] = words.slice(1).map((v, k) => num(v, `${what} (value ${k + 1})`) / 1e3);
    return {edge: [[x0, y0], [x1, y1]]};
  }
  return parseShape(String(text).trim(), what);
}
export function contactText(contact) {
  if (contact.outline) return 'outline';
  if (contact.edge) return 'edge ' + contact.edge.flat().map(v => g(v * 1e3)).join(' ');
  return shapeText(contact, {lines: false});
}

function meshPart(s) {
  return {edge_size_m: optional(s.edge_mm, 'the terminal edge size') === null ? null : num(s.edge_mm, 'the terminal edge size') / 1e3,
    far_size_m: optional(s.far_mm, 'the largest edge') === null ? null : num(s.far_mm, 'the largest edge') / 1e3,
    grade: num(s.grade, 'the mesh grade'), min_angle_deg: num(s.min_angle, 'the smallest angle')};
}
// The sipi.ir-drop/2 document of the form (several layers, vias, returns).
function stackDocument(s) {
  const first = String(s.plane_name).trim();
  const outline = parseShape(s.outline, 'outline');
  const layers = [{name: first, outline, holes: parseHoles(s.holes), thickness_m: num(s.thickness_um, 'the copper thickness') / 1e6,
    conductivity_s_per_m: num(s.conductivity, 'the conductivity'), z_m: num(s.plane_z_mm, 'the height of the first layer') / 1e3}];
  for (const row of s.layers) {
    const name = String(row.name).trim();
    layers.push({name, outline: String(row.outline).trim() === '' ? outline : parseShape(String(row.outline).replace(/;/g, '\n'), `outline of layer ${name}`),
      holes: String(row.holes).split(';').map(h => h.trim()).filter(Boolean).map((h, k) => parseShape(h, `hole ${k + 1} of layer ${name}`)),
      thickness_m: num(row.thickness_um, `the thickness of layer ${name}`) / 1e6, conductivity_s_per_m: num(row.conductivity, `the conductivity of layer ${name}`),
      z_m: num(row.z_mm, `the height of layer ${name}`) / 1e3});
  }
  const layerOf = row => String(row.layer ?? '').trim() || first;
  const sources = [], loads = [];
  for (const row of s.terminals) {
    const name = String(row.name).trim();
    const contact = contactShape(row.contact, name);
    if (row.role === 'source') sources.push({name, layer: layerOf(row), contact, voltage_v: num(row.value, `the voltage of ${name}`)});
    else {
      const ret = String(row.ret ?? '').trim();
      loads.push({name, current_a: num(row.value, `the current of ${name}`), supply: {layer: layerOf(row), contact},
        return: ret ? {layer: ret, contact: contactShape(String(row.ret_contact ?? '').trim() || row.contact, name)} : null});
    }
  }
  const vias = s.vias.map(row => {
    const name = String(row.name).trim();
    const given = String(row.r_mohm ?? '').trim();
    return {name, contact: contactShape(row.contact, name), layers: String(row.layers).split(',').map(l => l.trim()).filter(Boolean),
      barrel: given ? null : {drill_m: num(row.drill_mm, `the drill of via ${name}`) / 1e3, plating_m: num(row.plating_um, `the plating of via ${name}`) / 1e6,
        conductivity_s_per_m: num(row.sigma ?? '5.8e7', `the barrel conductivity of via ${name}`)},
      resistances_ohms: given ? given.split(',').map((r, k) => num(r, `resistance ${k + 1} of via ${name}`) / 1e3) : null};
  });
  return {schema: IR_DROP_STACK_SCHEMA, layers, sources, loads, vias, mesh: meshPart(s), output: {field: Boolean(s.field)}};
}
// The sipi.ir-drop/1 document of the form state (display units → SI), or sipi.ir-drop/2
// when the form has other layers, vias or a return. Where the form still shows a saved
// value, the saved number itself is kept (as for sipi.pdn/1).
export function irDropDocument(s) {
  // A return contact without a return layer would be dropped (the current would leave the copper).
  for (const row of s.terminals)
    if (row.role === 'sink' && String(row.ret_contact ?? '').trim() !== '' && String(row.ret ?? '').trim() === '')
      throw new Error(`Give ${String(row.name).trim()} a return layer, or empty its return contact.`);
  if (isStack(s)) {
    const built = stackDocument(s);
    return s.source?.schema === IR_DROP_STACK_SCHEMA ? reconcile(built, s.source) : built;
  }
  const built = {
    schema: IR_DROP_SCHEMA,
    plane: {outline: parseShape(s.outline, 'outline'), holes: parseHoles(s.holes),
      thickness_m: num(s.thickness_um, 'the copper thickness') / 1e6, conductivity_s_per_m: num(s.conductivity, 'the conductivity')},
    terminals: s.terminals.map(row => {
      const name = String(row.name).trim();
      const key = row.role === 'source' ? 'voltage_v' : 'current_a';
      return {name, role: row.role, contact: contactShape(row.contact, name), [key]: num(row.value, row.role === 'source' ? `the voltage of ${name}` : `the current of ${name}`)};
    }),
    mesh: meshPart(s),
    output: {field: Boolean(s.field)},
  };
  return s.source?.schema === IR_DROP_SCHEMA ? reconcile(built, s.source) : built;
}
export function stateFromIrDropDocument(doc) {
  const mm = v => v === null ? '' : g(v * 1e3);
  if (doc.schema === IR_DROP_STACK_SCHEMA) {
    const [first, ...others] = doc.layers;
    const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
    return {
      outline: shapeText(first.outline), holes: first.holes.map(h => shapeText(h, {lines: false})).join('\n'),
      thickness_um: g(first.thickness_m * 1e6), conductivity: g(first.conductivity_s_per_m), plane_name: first.name, plane_z_mm: mm(first.z_m),
      layers: others.map(l => ({name: l.name, z_mm: mm(l.z_m), thickness_um: g(l.thickness_m * 1e6), conductivity: g(l.conductivity_s_per_m),
        outline: same(l.outline, first.outline) ? '' : shapeText(l.outline, {lines: false}), holes: l.holes.map(h => shapeText(h, {lines: false})).join('; ')})),
      terminals: [...doc.sources.map(t => ({name: t.name, role: 'source', layer: t.layer, ret: '', contact: contactText(t.contact), value: g(t.voltage_v)})),
        ...doc.loads.map(t => ({name: t.name, role: 'sink', layer: t.supply.layer, ret: t.return ? t.return.layer : '', contact: contactText(t.supply.contact),
          ret_contact: t.return && !same(t.return.contact, t.supply.contact) ? contactText(t.return.contact) : '', value: g(t.current_a)}))],
      vias: doc.vias.map(v => ({name: v.name, contact: contactText(v.contact), layers: v.layers.join(', '),
        drill_mm: v.barrel ? g(v.barrel.drill_m * 1e3) : '0.3', plating_um: v.barrel ? g(v.barrel.plating_m * 1e6) : '25',
        sigma: v.barrel ? g(v.barrel.conductivity_s_per_m) : '5.8e7', r_mohm: v.resistances_ohms ? v.resistances_ohms.map(r => g(r * 1e3)).join(', ') : ''})),
      edge_mm: mm(doc.mesh.edge_size_m), far_mm: mm(doc.mesh.far_size_m), grade: g(doc.mesh.grade), min_angle: g(doc.mesh.min_angle_deg),
      field: doc.output.field, source: structuredClone(doc),
    };
  }
  const p = doc.plane;
  return {
    outline: shapeText(p.outline), holes: p.holes.map(h => shapeText(h, {lines: false})).join('\n'),
    thickness_um: g(p.thickness_m * 1e6), conductivity: g(p.conductivity_s_per_m),
    terminals: doc.terminals.map(t => ({name: t.name, role: t.role, contact: contactText(t.contact), value: g(t.role === 'source' ? t.voltage_v : t.current_a)})),
    edge_mm: mm(doc.mesh.edge_size_m), far_mm: mm(doc.mesh.far_size_m), grade: g(doc.mesh.grade), min_angle: g(doc.mesh.min_angle_deg),
    field: doc.output.field, source: structuredClone(doc),
    plane_name: 'top', plane_z_mm: '0', layers: [], vias: [],
  };
}

// JSON values compared regardless of key order.
const canonical = v => Array.isArray(v) ? v.map(canonical) : v && typeof v === 'object'
  ? Object.fromEntries(Object.keys(v).sort().map(k => [k, canonical(v[k])])) : v;
export const sameDocument = (a, b) => JSON.stringify(canonical(a)) === JSON.stringify(canonical(b));
// The form state of an opened document; a sipi.ir-drop/2 document the form would write back
// differently (a layer name with a comma, for example) is refused rather than changed.
export function openableState(doc) {
  const state = stateFromIrDropDocument(doc);
  if (doc.schema === IR_DROP_STACK_SCHEMA) {
    let built = null;
    try { built = irDropDocument(state); } catch { built = null; }
    if (!built || !sameDocument(built, doc))
      throw new Error('This sipi.ir-drop/2 document cannot be shown in the panel without changing it. Run it with “sipi run” or in Saved analysis.');
  }
  return state;
}

// A sequential ramp (light to dark) for the drop from the highest voltage on the plane.
const RAMP = ['#fff7bc', '#fee391', '#fec44f', '#fe9929', '#ec7014', '#cc4c02', '#8c2d04'];
export function rampColor(fraction) {
  const f = Math.min(1, Math.max(0, Number.isFinite(fraction) ? fraction : 0)) * (RAMP.length - 1);
  const k = Math.min(RAMP.length - 2, Math.floor(f)), u = f - k;
  const rgb = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
  const [a, b] = [rgb(RAMP[k]), rgb(RAMP[k + 1])];
  return '#' + a.map((v, i) => Math.round(v + (b[i] - v) * u).toString(16).padStart(2, '0')).join('');
}
// Drop (mV) of every triangle from the highest nodal voltage, and the range drawn.
export function triangleDrops(field) {
  const top = Math.max(...field.potential_v);
  const drops = field.triangles.map(([i, j, k]) => (top - (field.potential_v[i] + field.potential_v[j] + field.potential_v[k]) / 3) * 1e3);
  return {top, drops, largest: Math.max(0, ...drops)};
}
const SVG = 'http://www.w3.org/2000/svg';
export function drawDropMap(svg, field) {
  const xs = field.nodes.map(p => p[0]), ys = field.nodes.map(p => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const width = 560, scale = width / Math.max(x1 - x0, 1e-12), height = Math.max(60, Math.round((y1 - y0) * scale));
  svg.setAttribute('viewBox', `0 0 ${width} ${height + 28}`);
  const {drops, largest} = triangleDrops(field);
  const X = x => ((x - x0) * scale).toFixed(2), Y = y => ((y1 - y) * scale).toFixed(2);
  const shapes = field.triangles.map(([i, j, k], n) => {
    const path = document.createElementNS(SVG, 'polygon');
    path.setAttribute('points', [i, j, k].map(m => `${X(field.nodes[m][0])},${Y(field.nodes[m][1])}`).join(' '));
    const color = rampColor(largest > 0 ? drops[n] / largest : 0);
    path.setAttribute('fill', color); path.setAttribute('stroke', color); path.setAttribute('stroke-width', '0.4');
    return path;
  });
  const legend = document.createElementNS(SVG, 'g');
  RAMP.forEach((c, k) => {
    const r = document.createElementNS(SVG, 'rect');
    Object.entries({x: 140 + k * 40, y: height + 8, width: 40, height: 12, fill: c}).forEach(([a, v]) => r.setAttribute(a, v));
    legend.append(r);
  });
  const label = (x, anchor, text) => { const t = document.createElementNS(SVG, 'text'); t.setAttribute('x', x); t.setAttribute('y', height + 18); t.setAttribute('text-anchor', anchor); t.setAttribute('font-size', '11'); t.textContent = text; t.setAttribute('data-i18n-skip', ''); return t; };
  legend.append(label(134, 'end', '0 mV'), label(426, 'start', `${g(largest.toPrecision(3))} mV`));
  svg.replaceChildren(...shapes, legend);
  return {largest};
}
const LAYER_COLUMNS = [['name', 'Name'], ['z_mm', 'Height · mm'], ['thickness_um', 'Thickness · µm'], ['conductivity', 'Conductivity · S/m'],
  ['outline', 'Outline · mm (empty: the first layer’s)'], ['holes', 'Cutouts · mm (separated by ;)']];
const VIA_COLUMNS = [['name', 'Name'], ['contact', 'Contact · mm'], ['layers', 'Layers (in order, comma-separated)'], ['drill_mm', 'Drill · mm'],
  ['plating_um', 'Plating · µm'], ['r_mohm', 'Resistance · mΩ (empty: barrel)']];
const mv = v => `${(v * 1e3).toFixed(2)} mV`;
const volts = v => `${v.toFixed(5)} V`;

export function mountIrDrop(root, {transport, cancel, download}) {
  const field = (label, id) => `<label>${label}<input id="${id}" type="text" inputmode="decimal" autocomplete="off"></label>`;
  root.innerHTML = `<section class="power" id="ir-panel" aria-labelledby="ir-heading">
    <h2 id="ir-heading" class="analysis-title">DC voltage drop (IR drop)</h2>
    <p class="hint">The engine solves the steady DC current in one copper plane: sources hold their contact at a voltage, sinks draw their current spread over their contact edge (sipi.ir-drop/1). Every number comes from the engine.</p>
    <div class="fields">
      <label class="wide">Outline · mm (x, y per line, or circle x y r)<textarea id="ir-outline" rows="4" spellcheck="false"></textarea></label>
      <label class="wide">Cutouts · mm (one per line: circle x y r [segments], rect x0 y0 x1 y1 or polygon x1 y1 …)<textarea id="ir-holes" rows="2" spellcheck="false"></textarea></label>
      ${field('Copper thickness · µm', 'ir-thickness')}${field('Copper conductivity · S/m', 'ir-sigma')}</div>
    <h3>Terminals</h3>
    <p class="hint">A contact is a pad (circle x y r [segments], rect x0 y0 x1 y1 or polygon x1 y1 …), a straight piece of the outline (edge x0 y0 x1 y1) or the whole outline (outline). A source holds its contact at its voltage; a sink draws its current.</p>
    <div class="table-scroll"><table class="ir-terminals"><thead><tr><th scope="col">Name</th><th scope="col">Role</th><th scope="col">Contact · mm</th><th scope="col">Voltage · V or current · A</th><th scope="col">Layer (empty: first)</th><th scope="col">Return layer (sinks; empty: none)</th><th scope="col">Return contact · mm (empty: the same as the contact)</th><th scope="col"><span class="visually-hidden">Remove</span></th></tr></thead>
      <tbody id="ir-rows"></tbody></table></div>
    <div class="files"><button id="ir-add" type="button">Add terminal</button></div>
    <details class="analysis-advanced" id="ir-stack"><summary>Several layers and vias</summary>
      <p class="hint">The plane above is the first layer. Other layers share its outline unless one is given; vias join the listed layers through a barrel (drill and plating) or given segment resistances. A sink with a return layer returns its current on that layer (a ground plane), through its own return contact or, when that is empty, the same contact. With other layers, vias or a return the analysis is saved as sipi.ir-drop/2. The spreading around a via contact is a high estimate (1.3 to 2.2 times an independent 3D model). Each layer is solved once per via contact plus twice: 100 vias took about 3.7 minutes in the browser on a fast computer, close to the five-minute limit. Not modelled: AC, current through the thickness, temperature.</p>
      <div class="fields">${field('First layer name', 'ir-plane-name')}${field('First layer height · mm', 'ir-plane-z')}</div>
      <h3>Other layers</h3>
      <div class="table-scroll"><table class="ir-layers"><thead><tr>${LAYER_COLUMNS.map(([, t]) => `<th scope="col">${t}</th>`).join('')}<th scope="col"><span class="visually-hidden">Remove</span></th></tr></thead><tbody id="ir-layer-rows"></tbody></table></div>
      <div class="files"><button id="ir-add-layer" type="button">Add layer</button></div>
      <h3>Vias</h3>
      <div class="table-scroll"><table class="ir-vias"><thead><tr>${VIA_COLUMNS.map(([, t]) => `<th scope="col">${t}</th>`).join('')}<th scope="col"><span class="visually-hidden">Remove</span></th></tr></thead><tbody id="ir-via-rows"></tbody></table></div>
      <div class="files"><button id="ir-add-via" type="button">Add via</button></div></details>
    <details class="analysis-advanced"><summary>Mesh and output</summary><div class="fields">
      ${field('Terminal edge · mm (empty: default)', 'ir-edge')}${field('Largest edge · mm (empty: default)', 'ir-far')}${field('Grade', 'ir-grade')}${field('Smallest angle · degrees', 'ir-angle')}
      <label><span><input id="ir-field" type="checkbox"> Drop map in the result</span></label></div>
      <p class="hint">Empty sizes take the engine’s defaults: the smallest terminal size / 12 at the terminals and the outline extent / 30 elsewhere. A peak current density depends on the mesh; refine the terminal edge before reading one.</p></details>
    <div class="files"><button id="ir-run" class="primary" type="button">Calculate voltage drop</button><button id="ir-cancel" type="button" disabled>Cancel calculation</button></div>
    <p id="ir-status" class="status" role="status" aria-live="polite">Describe the plane and its terminals, then calculate.</p>
    <details class="analysis-advanced"><summary>Voltage drop files</summary><div class="files"><button id="ir-save" type="button">Save voltage drop analysis</button><button id="ir-open" type="button">Open voltage drop analysis or result…</button><button id="ir-export" type="button" disabled>Export result</button>
      <input id="ir-file" type="file" accept=".json,application/json" hidden></div></details>
    <div id="ir-result" class="panel" hidden>
      <p class="stale-note" id="ir-stale" hidden>Out of date: the inputs changed after this calculation. Calculate again; it cannot be exported.</p>
      <p id="ir-summary"></p>
      <label id="ir-map-layer-label" hidden>Map of layer<select id="ir-map-layer"></select></label>
      <svg id="ir-map" class="ch-plot" role="img" aria-label="Voltage drop across the copper plane" hidden></svg>
      <div class="table-scroll" id="ir-plane-table"><table class="ir-results"><thead><tr><th scope="col">Terminal</th><th scope="col">Role</th><th scope="col">Mean</th><th scope="col">Lowest</th><th scope="col">Highest</th><th scope="col">Current · A</th><th scope="col">Drop</th><th scope="col">Resistance · mΩ</th></tr></thead><tbody id="ir-result-rows"></tbody></table></div>
      <div id="ir-stack-result" hidden>
        <div class="table-scroll"><table class="ir-results"><thead><tr><th scope="col">Load</th><th scope="col">Current · A</th><th scope="col">Supply</th><th scope="col">Return</th><th scope="col">Across the load</th><th scope="col">Drop</th></tr></thead><tbody id="ir-load-rows"></tbody></table></div>
        <div class="table-scroll"><table class="ir-results"><thead><tr><th scope="col">Layer</th><th scope="col">Lowest</th><th scope="col">Highest</th><th scope="col">Copper loss · W</th></tr></thead><tbody id="ir-layer-result-rows"></tbody></table></div>
        <div class="table-scroll"><table class="ir-results"><thead><tr><th scope="col">Via</th><th scope="col">From layer</th><th scope="col">To layer</th><th scope="col">Current · A</th><th scope="col">Resistance · mΩ</th></tr></thead><tbody id="ir-via-result-rows"></tbody></table></div>
      </div>
    </div></section>`;
  const $ = id => root.querySelector('#' + id);
  const say = (text, tone = '') => { const s = $('ir-status'); s.textContent = text; s.classList.toggle('error', tone === 'error'); s.classList.toggle('busy', tone === 'busy'); s.classList.toggle('success', tone === 'success'); };
  const IDS = {outline: 'ir-outline', holes: 'ir-holes', thickness_um: 'ir-thickness', conductivity: 'ir-sigma', edge_mm: 'ir-edge', far_mm: 'ir-far', grade: 'ir-grade', min_angle: 'ir-angle', field: 'ir-field',
    plane_name: 'ir-plane-name', plane_z_mm: 'ir-plane-z'};
  const TABLES = [['layers', 'ir-layer-rows', LAYER_COLUMNS, 'layer'], ['vias', 'ir-via-rows', VIA_COLUMNS, 'via']];
  let state = defaultIrDropState(), receiptText = '', busy = false, shown = false, lastField = null;
  function tableRow(row, index, columns, what) {
    const tr = document.createElement('tr'); tr.dataset.index = String(index);
    for (const [key, label] of columns) {
      const el = Object.assign(document.createElement('input'), {type: 'text', autocomplete: 'off', value: row[key] ?? '', className: 'irs-' + key});
      el.ariaLabel = `${label} of ${what} ${index + 1}`;
      const td = document.createElement('td'); td.append(el); tr.append(td);
    }
    const remove = Object.assign(document.createElement('button'), {type: 'button', className: 'ir-remove-row', textContent: 'Remove'}); remove.ariaLabel = `Remove ${what} ${index + 1}`;
    const td = document.createElement('td'); td.append(remove); tr.append(td);
    return tr;
  }
  const renderTables = () => { for (const [key, body, columns, what] of TABLES) $(body).replaceChildren(...state[key].map((row, k) => tableRow(row, k, columns, what))); };
  function readTables() {
    for (const [key, body] of TABLES) for (const tr of $(body).children) {
      const row = state[key][Number(tr.dataset.index)];
      for (const el of tr.querySelectorAll('input')) row[el.className.replace(/^irs-/, '')] = el.value;
    }
  }

  function rowElement(row, index) {
    const tr = document.createElement('tr'); tr.dataset.index = String(index);
    const cell = child => { const td = document.createElement('td'); td.append(child); return td; };
    const input = (key, label) => { const el = Object.assign(document.createElement('input'), {type: 'text', autocomplete: 'off', value: row[key] ?? '', className: 'ir-' + key}); el.ariaLabel = `${label} of terminal ${index + 1}`; return el; };
    const role = document.createElement('select'); role.className = 'ir-role'; role.ariaLabel = `Role of terminal ${index + 1}`;
    role.replaceChildren(...[['source', 'Source'], ['sink', 'Sink']].map(([v, t]) => Object.assign(document.createElement('option'), {value: v, textContent: t}))); role.value = row.role;
    const remove = Object.assign(document.createElement('button'), {type: 'button', className: 'ir-remove', textContent: 'Remove'}); remove.ariaLabel = `Remove terminal ${index + 1}`;
    const ret = input('ret', 'Return layer'); ret.disabled = row.role !== 'sink' || busy;
    const retContact = input('ret_contact', 'Return contact'); retContact.disabled = row.role !== 'sink' || busy;
    tr.append(cell(input('name', 'Name')), cell(role), cell(input('contact', 'Contact')), cell(input('value', 'Value')), cell(input('layer', 'Layer')), cell(ret), cell(retContact), cell(remove));
    return tr;
  }
  const renderRows = () => $('ir-rows').replaceChildren(...state.terminals.map(rowElement));
  function readRows() {
    for (const tr of $('ir-rows').children) {
      const row = state.terminals[Number(tr.dataset.index)];
      for (const el of tr.querySelectorAll('input, select')) row[el.className.replace(/^ir-/, '')] = el.value;
    }
    readTables();
  }
  function writeForm(s) {
    state = structuredClone(s);
    for (const [key, id] of Object.entries(IDS)) { const el = $(id); if (el.type === 'checkbox') el.checked = Boolean(state[key]); else el.value = state[key]; }
    renderRows(); renderTables(); $('ir-stack').open ||= isStack(state); controls();
  }
  function readForm() {
    readRows();
    for (const [key, id] of Object.entries(IDS)) { const el = $(id); state[key] = el.type === 'checkbox' ? el.checked : el.value; }
    return state;
  }
  function controls() {
    for (const el of root.querySelectorAll('input, select, textarea, #ir-add, #ir-add-layer, #ir-add-via, #ir-run, #ir-save, #ir-open, .ir-remove, .ir-remove-row')) el.disabled = busy;
    for (const tr of $('ir-rows').children) for (const el of tr.querySelectorAll('.ir-ret, .ir-ret_contact')) el.disabled = busy || tr.querySelector('.ir-role').value !== 'sink';
    $('ir-map-layer').disabled = busy;
    $('ir-cancel').disabled = !busy;
    $('ir-export').disabled = busy || !receiptText || $('ir-result').classList.contains('stale');
  }
  function stale() {
    if (!shown) return;
    $('ir-result').classList.add('stale'); $('ir-stale').hidden = false; $('ir-export').disabled = true;
  }
  async function task(label, work) {
    if (busy) return;
    const from = root.contains(document.activeElement) ? document.activeElement : null;
    busy = true; controls(); say(label, 'busy');
    if (from) $('ir-cancel').focus({preventScroll: true});
    try { await work(); }
    catch (error) { say(error.name === 'AbortError' ? 'Calculation cancelled. No result retained.' : error.message, 'error'); }
    finally {
      busy = false; controls();
      const now = document.activeElement;
      if (from?.isConnected && !from.disabled && (!now || now === document.body || now === $('ir-cancel'))) from.focus({preventScroll: true});
    }
  }
  function clearResult() { shown = false; receiptText = ''; $('ir-result').hidden = true; }
  function drawMap(field) {
    const map = $('ir-map');
    map.hidden = !field;
    if (field) drawDropMap(map, field); else map.replaceChildren();
  }
  function renderStack(r) {
    $('ir-plane-table').hidden = true; $('ir-stack-result').hidden = false;
    const worst = r.loads.filter(l => l.drop_v !== null).sort((a, b) => b.drop_v - a.drop_v)[0];
    $('ir-summary').textContent = [worst ? `Largest drop ${mv(worst.drop_v)} at ${worst.name}` : 'Several sources: no drop from a single source',
      `copper and barrel loss ${r.power_loss_w.toPrecision(4)} W`, `${r.layers.length} layers, ${r.vias.length} via segments`].join(' · ');
    const row = (cells, skip = [0]) => {
      const tr = document.createElement('tr');
      cells.forEach((text, k) => { const td = Object.assign(document.createElement('td'), {textContent: text}); if (skip.includes(k)) td.setAttribute('data-i18n-skip', ''); tr.append(td); });
      return tr;
    };
    $('ir-load-rows').replaceChildren(...r.loads.map(l => row([l.name, l.current_a.toPrecision(6), volts(l.supply_v), l.return_v === null ? '—' : volts(l.return_v), volts(l.voltage_v), l.drop_v === null ? '—' : mv(l.drop_v)])));
    $('ir-layer-result-rows').replaceChildren(...r.layers.map(l => row([l.name, volts(l.min_v), volts(l.max_v), l.power_loss_w.toPrecision(4)])));
    $('ir-via-result-rows').replaceChildren(...r.vias.map(v => row([v.via, v.upper, v.lower, v.current_a.toPrecision(5), (v.resistance_ohms * 1e3).toPrecision(5)], [0, 1, 2])));
    const select = $('ir-map-layer'), fields = r.field ?? [];
    $('ir-map-layer-label').hidden = !fields.length;
    select.replaceChildren(...fields.map((f, k) => Object.assign(document.createElement('option'), {value: String(k), textContent: f.name})));
    lastField = fields;
    drawMap(fields[0] ?? null);
    controls();
  }
  function renderResult(r) {
    shown = true; $('ir-result').hidden = false; $('ir-result').classList.remove('stale'); $('ir-stale').hidden = true;
    if (r.model === 'plane-stack-ir-drop') { renderStack(r); return; }
    $('ir-plane-table').hidden = false; $('ir-stack-result').hidden = true; $('ir-map-layer-label').hidden = true; lastField = null;
    const worst = r.sinks.filter(s => s.drop_v !== null).sort((a, b) => b.drop_v - a.drop_v)[0];
    $('ir-summary').textContent = [worst ? `Largest drop ${mv(worst.drop_v)} at ${worst.name}` : 'Several sources: no drop from a single source',
      `copper loss ${r.power_loss_w.toPrecision(4)} W`, `largest current density ${(r.max_current_density_a_per_m2 / 1e6).toPrecision(4)} A/mm²`,
      `${r.mesh.nodes} mesh nodes`].join(' · ');
    const map = $('ir-map');
    map.hidden = !r.field;
    if (r.field) drawDropMap(map, r.field); else map.replaceChildren();
    const drop = Object.fromEntries(r.sinks.map(s => [s.name, s]));
    $('ir-result-rows').replaceChildren(...r.terminals.map(t => {
      const tr = document.createElement('tr'), s = drop[t.name];
      for (const [k, text] of [t.name, t.role === 'source' ? 'Source' : 'Sink', volts(t.mean_v), volts(t.min_v), volts(t.max_v), t.current_a.toPrecision(6),
        s?.drop_v == null ? '—' : mv(s.drop_v), s?.resistance_ohms == null ? '—' : (s.resistance_ohms * 1e3).toPrecision(5)].entries()) {
        const td = Object.assign(document.createElement('td'), {textContent: text});
        if (k === 0) td.setAttribute('data-i18n-skip', '');
        tr.append(td);
      }
      return tr;
    }));
    controls();
  }
  const documentText = () => transport.run({action: 'irdrop-document', document: irDropDocument(readForm())});

  $('ir-rows').addEventListener('input', () => { readRows(); stale(); });
  $('ir-rows').addEventListener('change', () => { readRows(); stale(); controls(); });
  $('ir-rows').addEventListener('click', event => {
    if (!event.target.classList.contains('ir-remove')) return;
    readRows(); state.terminals.splice(Number(event.target.closest('tr').dataset.index), 1); renderRows(); controls(); stale();
  });
  $('ir-add').addEventListener('click', () => {
    readRows(); state.terminals.push({name: `load${state.terminals.length}`, role: 'sink', contact: 'circle 30 35 1 32', value: '1'});
    renderRows(); controls(); stale();
  });
  for (const id of Object.values(IDS)) $(id).addEventListener($(id).type === 'checkbox' ? 'change' : 'input', () => { readForm(); stale(); });
  for (const [key, body] of TABLES) {
    $(body).addEventListener('input', () => { readTables(); stale(); });
    $(body).addEventListener('click', event => {
      if (!event.target.classList.contains('ir-remove-row')) return;
      readRows(); state[key].splice(Number(event.target.closest('tr').dataset.index), 1); renderTables(); controls(); stale();
    });
  }
  $('ir-add-layer').addEventListener('click', () => { readRows(); state.layers.push(newLayer(state.layers.length)); renderTables(); controls(); stale(); });
  $('ir-add-via').addEventListener('click', () => {
    readRows(); state.vias.push(newVia(state.vias.length, [String(state.plane_name).trim() || 'top', ...state.layers.slice(0, 1).map(l => String(l.name).trim())]));
    renderTables(); controls(); stale();
  });
  $('ir-map-layer').addEventListener('change', () => { if (lastField) drawMap(lastField[Number($('ir-map-layer').value)] ?? null); });
  $('ir-run').addEventListener('click', () => task('Calculating the voltage drop in the engine…', async () => {
    const built = await documentText();
    const reply = await transport.run({action: 'irdrop-run', text: built.document_text});
    const execution = reply.receipt.execution;
    if (execution.status !== 'complete') { clearResult(); throw new Error(execution.error?.message ?? 'The voltage drop analysis did not complete.'); }
    receiptText = reply.receipt_text; renderResult(execution.result);
    say('Calculated.', 'success');
  }));
  $('ir-cancel').addEventListener('click', () => { cancel?.(); });
  $('ir-save').addEventListener('click', () => task('Preparing the voltage drop analysis file…', async () => {
    const built = await documentText();
    download('sipi-ir-drop.json', built.document_text + '\n');
    say('Saved sipi-ir-drop.json. Run it with “sipi run FILE --output result.json”.', 'success');
  }));
  $('ir-export').addEventListener('click', () => { if (receiptText && !$('ir-result').classList.contains('stale')) download('sipi-ir-drop-result.json', receiptText); });
  $('ir-open').addEventListener('click', () => $('ir-file').click());
  $('ir-file').addEventListener('change', () => {
    const file = $('ir-file').files[0]; $('ir-file').value = ''; if (!file) return;
    task(`Reading ${file.name}…`, async () => {
      if (file.size > 12 * 1024 * 1024) throw new Error('Voltage drop files must be at most 12 MiB.');
      const text = await file.text();
      const reply = await transport.run({action: 'irdrop-open', text});
      writeForm(openableState(reply.document));
      if (reply.kind === 'receipt') {
        if (reply.status !== 'complete') { clearResult(); throw new Error(reply.error?.message ?? 'The receipt records a failed voltage drop analysis.'); }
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
  writeForm(defaultIrDropState());
  return {state: () => readForm()};
}
