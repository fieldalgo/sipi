// Module 2, loss & channel: model lines from the current design (sipi.transmission-line/8),
// Touchstone files, mixed-mode and crosstalk views, group delay, explicit reference changes,
// cascades (sipi.network-assembly/2), .sNp export and measured-versus-model comparison
// (sipi.network-comparison/1, comparison.js). Every number shown comes from the engine;
// this file builds requests, lays out ports and draws the returned arrays.
import {dcNoteKind, DC_GUIDANCE} from './dc.js';
import {mountComparison} from './comparison.js';
import {mountMaterials} from './materials.js';

export const MAX_LINE_FREQUENCIES = 201;
const COLORS = ['#17705f', '#bb722b', '#3a5fa8', '#a83a6e', '#6b7d1f', '#7a4bb3', '#1f7f9a', '#9a5a1f'];

export function linspace(start, stop, points) {
  if (!Number.isInteger(points) || points < 2 || points > MAX_LINE_FREQUENCIES) throw new Error(`Use 2 to ${MAX_LINE_FREQUENCIES} frequency points.`);
  if (!(Number.isFinite(start) && Number.isFinite(stop) && start >= 0 && stop > start)) throw new Error('Use increasing frequencies from 0 Hz.');
  return Array.from({length: points}, (_, i) => i === points - 1 ? stop : start + (stop - start) * i / (points - 1));
}
// A transmission-line/8 document for a cross-section document returned by the engine.
// materials maps layer names to sipi.dielectric documents (materials.js); {} keeps every
// layer's section value, as before.
export function lineDocument(section, {frequency_hz, length_m, reference_ohms, conductivity, roughness, ground_thickness, materials = {}}) {
  if (!(length_m > 0) || !(reference_ohms > 0) || !(conductivity > 0) || !(ground_thickness >= 0)) throw new Error('Enter a positive length, reference, conductivity and a ground thickness ≥ 0.');
  if (frequency_hz.length > MAX_LINE_FREQUENCIES) throw new Error(`At most ${MAX_LINE_FREQUENCIES} frequencies.`);
  return {schema: 'sipi.transmission-line/8', cross_section: section, frequency_hz, materials, length_m, reference_ohms,
    conductor: {kind: 'surface', conductivity, ground_thickness, relative_permeability: 1, roughness}};
}
// Touchstone port count from the file name (.s4p → 4); names default to p1…pN.
export function touchstonePorts(fileName) {
  const match = /\.s(\d+)p$/i.exec(fileName);
  return match ? Number(match[1]) : null;
}
// Suggested download name of an exported network: the shown label (for a Touchstone file,
// its own name) and the extension of the exported network, added once. Letters, marks and
// digits of every script stay, so 원본.s2p and 측정.s2p remain different names; each run of
// other characters, including path separators, control and invisible format characters,
// becomes one '_' as before. Leading dots are dropped (no hidden file); a label without any
// letter or digit becomes 'network'.
export function exportFileName(label, extension) {
  const stem = String(label).normalize('NFC').replace(/[^\p{L}\p{M}\p{N}\p{Pc}.-]+/gu, '_').replace(/\.s\d+p$/i, '').replace(/^\.+/, '');
  return `${/[\p{L}\p{N}]/u.test(stem) ? stem : 'network'}.${extension}`;
}
export function portNames(text, ports) {
  const names = text.split(',').map(s => s.trim()).filter(Boolean);
  if (names.length !== ports) throw new Error(`Enter ${ports} port names, separated by commas.`);
  if (new Set(names).size !== names.length) throw new Error('Port names must be unique.');
  return names;
}
// Default near+/near-/far+/far- order for a two-signal line network from the engine.
export function defaultPortMap(names) {
  if (names.length !== 4) return null;
  const near = names.filter(n => n.startsWith('near')), far = names.filter(n => n.startsWith('far'));
  return near.length === 2 && far.length === 2 ? [near[0], near[1], far[0], far[1]] : [...names];
}
// One assembly join: ports remaining after the pairs, and explicit unique output names.
export function joinLayout(current, added, pairs, label) {
  const used = new Set(), seenNew = new Set();
  for (const [a, b] of pairs) {
    if (!current.includes(a) || !added.includes(b)) throw new Error('Each pair joins a current port to a port of the added network.');
    if (used.has(a) || seenNew.has(b)) throw new Error('A port can be joined only once.');
    used.add(a); seenNew.add(b);
  }
  if (!pairs.length) throw new Error('Join at least one pair of ports.');
  const left = current.filter(n => !used.has(n)), right = added.filter(n => !seenNew.has(n));
  if (!left.length && !right.length) throw new Error('At least one external port must remain.');
  const names = [...left, ...right.map(n => left.includes(n) ? `${label}:${n}` : n)];
  if (new Set(names).size !== names.length) throw new Error('Remaining port names collide; rename the ports of the added network.');
  return names;
}
export function assemblyDocument(components, joins) {
  if (components.length < 2 || joins.length !== components.length - 1) throw new Error('A cascade needs at least two networks and one join per added network.');
  return {schema: 'sipi.network-assembly/2', network: components[0],
    connections: joins.map((join, i) => ({network: components[i + 1], ports: join.pairs, port_names: join.names}))};
}

function svgNode(name, attrs, text) {
  const e = document.createElementNS('http://www.w3.org/2000/svg', name);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}
// Line plot of engine arrays; x is frequency in Hz drawn in GHz unless xLabel/xScale say otherwise.
export function plot(svg, series, {yLabel, xLabel = 'Frequency · GHz', xScale = 1e-9}) {
  const W = 760, H = 300, L = 64, R = 12, T = 12, B = 40;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.replaceChildren();
  const xs = series.flatMap(s => s.x), ys = series.flatMap(s => s.y).filter(y => y !== null && Number.isFinite(y));
  if (!xs.length || !ys.length) return;
  let [x0, x1] = [Math.min(...xs), Math.max(...xs)], [y0, y1] = [Math.min(...ys), Math.max(...ys)];
  if (x1 === x0) x1 = x0 + 1;
  // A range far below the values' own size is rounding, not a trend: draw it flat.
  const least = Math.max(Math.abs(y0), Math.abs(y1)) * 1e-6;
  if (y1 - y0 <= least) { const mid = (y0 + y1) / 2, half = Math.max(Math.abs(mid) * 1e-3, 1e-300) || 1; y0 = mid - half; y1 = mid + half; }
  if (y1 === y0) { y0 -= 1; y1 += 1; }
  const X = x => L + (x - x0) / (x1 - x0) * (W - L - R), Y = y => T + (y1 - y) / (y1 - y0) * (H - T - B);
  svg.append(svgNode('rect', {x: L, y: T, width: W - L - R, height: H - T - B, class: 'plot-frame'}));
  for (let i = 0; i <= 4; i++) {
    // Ticks within rounding of zero print as 0.
    const snap = (v, span) => Math.abs(v) < Math.abs(span) * 1e-9 ? 0 : v;
    const yv = snap(y0 + (y1 - y0) * i / 4, y1 - y0), xv = snap(x0 + (x1 - x0) * i / 4, x1 - x0);
    svg.append(svgNode('text', {x: L - 6, y: Y(yv) + 4, class: 'plot-tick', 'text-anchor': 'end'}, yv.toPrecision(3)));
    svg.append(svgNode('text', {x: X(xv), y: H - B + 16, class: 'plot-tick', 'text-anchor': 'middle'}, (xv * xScale).toPrecision(3)));
  }
  svg.append(svgNode('text', {x: (L + W - R) / 2, y: H - 6, class: 'plot-label', 'text-anchor': 'middle'}, xLabel));
  svg.append(svgNode('text', {x: 14, y: T + (H - T - B) / 2, class: 'plot-label', transform: `rotate(-90 14 ${T + (H - T - B) / 2})`, 'text-anchor': 'middle'}, yLabel));
  series.forEach((s, i) => {
    if (s.markers) {   // points only, e.g. cursor samples
      s.x.forEach((x, k) => { const y = s.y[k]; if (y !== null && Number.isFinite(y)) svg.append(svgNode('circle', {cx: X(x), cy: Y(y), r: 3, fill: COLORS[i % COLORS.length], class: 'plot-marker'})); });
      svg.append(svgNode('text', {x: L + 8 + (i % 4) * 170, y: T + 16 + Math.floor(i / 4) * 16, fill: COLORS[i % COLORS.length], class: 'plot-legend'}, s.name));
      return;
    }
    // Undefined samples (null or non-finite) break the line; nothing is drawn across them.
    const runs = [[]];
    s.x.forEach((x, k) => { const y = s.y[k]; if (y === null || !Number.isFinite(y)) { if (runs.at(-1).length) runs.push([]); } else runs.at(-1).push([X(x), Y(y)].join(',')); });
    for (const run of runs.filter(r => r.length)) {
      if (run.length === 1) { const [cx, cy] = run[0].split(','); svg.append(svgNode('circle', {cx, cy, r: 2.5, fill: COLORS[i % COLORS.length]})); }
      else svg.append(svgNode('polyline', {points: run.join(' '), fill: 'none', stroke: COLORS[i % COLORS.length], 'stroke-width': 2}));
    }
    svg.append(svgNode('text', {x: L + 8 + (i % 4) * 170, y: T + 16 + Math.floor(i / 4) * 16, fill: COLORS[i % COLORS.length], class: 'plot-legend'}, s.name));
  });
}

// The engine session runs one request at a time; group delay, views, cascades and
// comparisons of this module wait their turn instead of being refused.
export function serialTransport(transport) {
  let tail = Promise.resolve();
  return {run(request) { const next = tail.then(() => transport.run(request)); tail = next.catch(() => {}); return next; }};
}

export function mountChannel(root, {transport: session, crossSection, onNetworks = () => {}}) {
  const transport = serialTransport(session);
  const networks = []; // {id, label, kind, view, source (assembly component), line?}
  // The view the user chose; shown whenever the current network supports it.
  let active = null, busy = false, generation = 0, wantedMode = 'single';
  root.innerHTML = `<div class="channel catalog-main">
    <h1 class="analysis-title" id="ch-heading">Loss &amp; channel</h1>
    <div class="analysis-layout">
      <section class="analysis-canvas" aria-labelledby="ch-figure-title">
        <h2 id="ch-figure-title">Model line</h2>
        <div class="analysis-grid"><svg class="analysis-art" viewBox="0 0 560 230" role="img" aria-labelledby="ch-figure-title">
          <g class="art-wire" fill="none"><path d="M64 115 H143 L172 90 H390 L418 115 H496"/><path d="M64 130 H150 L179 105 H384 L412 130 H496"/></g>
          <g class="art-terminal"><rect x="38" y="99" width="32" height="46" rx="5"/><rect x="490" y="99" width="32" height="46" rx="5"/></g>
          <g class="art-dim"><path d="M70 160v14m0-7h420m0-7v14"/></g>
          <g class="art-label"><text x="68" y="77">Near end</text><text x="493" y="77">Far end</text></g>
          <text id="ch-length-mark" class="art-number" x="280" y="197"></text>
        </svg></div>
        <p id="ch-status" class="status" role="status" aria-live="polite">Add a model line from the current design or open a Touchstone file.</p>
        <p id="ch-guidance" class="hint eye-guidance" hidden></p>
        <div id="ch-list" class="ch-list" role="radiogroup" aria-label="Networks"></div>
      </section>
      <section class="analysis-inspector">
      <details open><summary>Model line from the current design</summary>
        <form id="ch-line-form"><div class="fields">
          <label>Start · GHz<input id="ch-start" type="number" value="0.1" min="0" step="any" required></label>
          <label>Stop · GHz<input id="ch-stop" type="number" value="20" min="0" step="any" required></label>
          <label>Points<input id="ch-points" type="number" value="41" min="2" max="${MAX_LINE_FREQUENCIES}" step="1" required></label>
          <label>Length · mm<input id="ch-length" type="number" value="100" min="0" step="any" required></label>
          <label>Reference · Ω<input id="ch-zref" type="number" value="50" min="0" step="any" required></label>
          </div><details class="analysis-advanced"><summary>Conductor and frequency settings</summary><div class="fields"><label>Conductivity · MS/m<input id="ch-sigma" type="number" value="58" min="0" step="any" required></label>
          <label>Roughness<select id="ch-rough"><option value="smooth">Smooth</option><option value="hammerstad">Hammerstad · RMS</option></select></label>
          <label>RMS roughness · µm<input id="ch-rms" type="number" value="0.5" min="0" step="any"></label>
          <label>Ground thickness · mm<input id="ch-ground" type="number" value="0.035" min="0" step="any" required></label>
          <label>Frequencies from<select id="ch-match"><option value="">This grid</option></select></label></div>
          <p class="hint">The engine extracts R, L, G, C at each frequency with one surface metal for traces and ground, then forms the line S-parameters. Quasi-TEM cross-section model; check validity at the highest frequency.</p>
          </details><details class="analysis-advanced" id="ch-materials-box"><summary>Layer materials</summary><div id="ch-materials"></div></details>
          <button id="ch-line-run" class="primary" type="submit">Calculate line</button></form></details>
      <details><summary>Touchstone file</summary>
        <div class="fields"><label>Port names<input id="ch-names" type="text" placeholder="p1, p2, …" autocomplete="off"></label></div>
        <p class="hint">Name the ports in the file's own order; naming does not rewire a fixture. The engine reads Touchstone 1.x/2.0 single-ended S data without interpolation or renormalisation.</p>
        <button id="ch-ts-open" type="button">Open .sNp…</button><input id="ch-ts-file" type="file" accept=".s1p,.s2p,.s3p,.s4p,.s5p,.s6p,.s8p,.snp,text/plain" hidden></details>
    </section></div>
    <section class="panel" id="ch-view" hidden aria-labelledby="ch-view-heading"><div class="panel-heading"><h2 id="ch-view-heading">Network</h2><span class="tag" id="ch-basis"></span></div>
      <p id="ch-summary" class="hint"></p>
      <div class="fields">
        <label>Show<select id="ch-mode"><option value="single">Single-ended S</option><option value="mixed">Mixed-mode S</option><option value="crosstalk">NEXT / FEXT</option></select></label>
        <label>Near + <select id="ch-map0"></select></label><label>Near − <select id="ch-map1"></select></label>
        <label>Far + <select id="ch-map2"></select></label><label>Far − <select id="ch-map3"></select></label>
        <label><span><input id="ch-renorm" type="checkbox"> Change reference to · Ω</span><input id="ch-renorm-value" type="number" value="50" min="0" step="any"></label></div>
      <p class="hint" id="ch-map-note">Mixed-mode and crosstalk need four ports with equal references, in the order near +, near −, far +, far −.</p>
      <div id="ch-entries" class="ch-entries" aria-label="S-parameters shown"></div>
      <svg id="ch-mag" class="ch-plot" role="img" aria-label="Magnitude in dB"></svg>
      <svg id="ch-phase" class="ch-plot" role="img" aria-label="Phase in degrees"></svg>
      <div class="fields"><label>Group delay floor · |S|<input id="ch-gd-floor" type="number" value="0" min="0" step="any"></label></div>
      <svg id="ch-delay" class="ch-plot" role="img" aria-label="Group delay in picoseconds"></svg>
      <p class="hint" id="ch-gd-status" role="status" hidden></p>
      <p class="hint" id="ch-gd-note">Group delay τg = −dφ/dω is calculated by the engine from the stored samples (second-order differences, no smoothing). Samples where |S| is at or below the floor are undefined and not drawn; the phase must change by less than π between samples.</p>
      <div id="ch-rlgc" hidden><h3>R, L, G, C per metre</h3><div class="table-scroll"><table><thead><tr id="ch-rlgc-head"></tr></thead><tbody id="ch-rlgc-rows"></tbody></table></div></div>
      <div class="files"><button id="ch-export" type="button">Export .sNp</button><button id="ch-add" type="button">Add to cascade</button></div>
      <p class="hint">Magnitudes below −300 dB are drawn at the display floor; exported S is never clipped.</p>
    </section>
    <section class="panel" id="ch-cascade" hidden aria-labelledby="ch-cascade-heading"><h2 id="ch-cascade-heading">Cascade</h2>
      <p class="hint">Networks are joined in order through explicit port pairs. Frequencies must match exactly and joined ports need identical references; nothing is interpolated or renormalised.</p>
      <ol id="ch-cascade-list"></ol>
      <div class="files"><button id="ch-cascade-run" class="primary" type="button">Calculate cascade</button><button id="ch-cascade-clear" type="button">Clear</button></div></section>
    <details class="analysis-extra"><summary>Network comparison</summary><div id="ch-compare-root"></div></details>
  </div>`;
  const $ = id => root.querySelector('#' + id);
  const say = (text, tone = '') => { const s = $('ch-status'); s.textContent = text; s.classList.toggle('error', tone === 'error'); s.classList.toggle('busy', tone === 'busy'); s.classList.toggle('success', tone === 'success');
    // A wide line the fast loss path refuses: the engine message stays, a guidance line follows.
    const kind = tone === 'error' ? dcNoteKind(text) : null;
    $('ch-guidance').hidden = kind !== 'wide-line'; $('ch-guidance').textContent = kind === 'wide-line' ? DC_GUIDANCE['wide-line'] : ''; };
  const cascade = []; // {network, pairs: [[current, new]]}
  // Layer materials of the model line (sipi.dielectric documents), read from the current design.
  const gridEnds = () => {
    const match = networks.find(n => n.id === $('ch-match').value);
    const f = match ? match.view.network.frequency_hz : [Number($('ch-start').value) * 1e9, Number($('ch-stop').value) * 1e9];
    return [f[0], f.at(-1)];
  };
  const materials = mountMaterials($('ch-materials'), {transport, frequencies: gridEnds, download: (name, text) => download(name, text),
    names: async () => (await transport.run({action: 'material-names', document: (await crossSection()).document})).materials});
  // Disabling the focused control drops keyboard focus to the page; afterwards it returns to the
  // control that started the task, unless the user has moved focus elsewhere meanwhile.
  let returnFocus = null;
  function lock(on) {
    if (on) { const active = document.activeElement; returnFocus = active && root.contains(active) ? active : null; }
    busy = on; for (const el of root.querySelectorAll('button, input, select, textarea')) if (!el.closest('#ch-compare-root') && !el.closest('#ch-materials')) el.disabled = on;
    materials.setDisabled(on);
    if (!on) {
      refreshControls();
      const current = document.activeElement;
      if (returnFocus?.isConnected && !returnFocus.disabled && (!current || current === document.body)) returnFocus.focus({preventScroll: true});
      returnFocus = null;
    }
  }
  function download(name, text) {
    const url = URL.createObjectURL(new Blob([text], {type: 'text/plain'}));
    const a = document.createElement('a'); a.href = url; a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  async function run(label, work) {
    if (busy) return;
    const version = ++generation; lock(true); say(label, 'busy');
    try { await work(() => version === generation); } catch (error) { if (version === generation) say(error.message, 'error'); }
    finally { if (version === generation) lock(false); else busy = false; }
  }
  function addNetwork(entry) {
    networks.push(entry); active = entry;
    $('ch-match').append(Object.assign(document.createElement('option'), {value: entry.id, textContent: entry.label}));
    renderList(); renderView(); comparison.refresh(); onNetworks();
  }
  function renderList() {
    $('ch-list').replaceChildren(...networks.map(n => {
      const label = document.createElement('label'), input = Object.assign(document.createElement('input'), {type: 'radio', name: 'ch-active', checked: n === active});
      const v = n.view.network;
      input.addEventListener('change', () => { active = n; renderView(); });
      label.append(input, ` ${n.label} — ${v.port_names.length} ports, ${(v.frequency_hz[0] / 1e9).toPrecision(4)}–${(v.frequency_hz.at(-1) / 1e9).toPrecision(4)} GHz, ${v.frequency_hz.length} points, reference ${[...new Set(v.reference_ohms)].join('/')} Ω`);
      return label;
    }));
  }
  function refreshControls() {
    const v = active?.view, four = v?.network.port_names.length === 4;
    for (let i = 0; i < 4; i++) $(`ch-map${i}`).disabled = busy || !four;
    $('ch-mode').querySelector('[value=mixed]').disabled = !v?.mixed; $('ch-mode').querySelector('[value=crosstalk]').disabled = !v?.crosstalk;
    $('ch-export').disabled = busy || !v?.touchstone; $('ch-renorm-value').disabled = busy || !$('ch-renorm').checked;
    $('ch-cascade').hidden = !cascade.length;
  }
  function entries(names) {
    const box = $('ch-entries'), previous = new Set([...box.querySelectorAll('input:checked')].map(i => i.value));
    const n = names.length, keys = [];
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) keys.push([i, j]);
    const fallback = new Set(n === 1 ? ['0,0'] : ['1,0', '0,0']);
    box.replaceChildren(...keys.map(([i, j]) => {
      const label = document.createElement('label'), input = Object.assign(document.createElement('input'), {type: 'checkbox', value: `${i},${j}`});
      input.checked = previous.size ? previous.has(input.value) : fallback.has(input.value);
      input.addEventListener('change', draw);
      label.append(input, ` S(${names[i]}, ${names[j]})`); return label;
    }));
  }
  function draw() {
    const v = active?.view; if (!v) return;
    const mode = $('ch-mode').value;
    if (mode === 'crosstalk' && v.crosstalk) {
      const x = v.network.frequency_hz;
      plot($('ch-mag'), [{name: `NEXT S(${v.crosstalk.next_ports.join(', ')})`, x, y: v.crosstalk.next_db}, {name: `FEXT S(${v.crosstalk.fext_ports.join(', ')})`, x, y: v.crosstalk.fext_db}], {yLabel: 'dB'});
      $('ch-phase').replaceChildren(); $('ch-delay').replaceChildren(); $('ch-entries').hidden = true; return;
    }
    const net = mode === 'mixed' && v.mixed ? v.mixed : v.network;
    $('ch-entries').hidden = false;
    const picked = [...$('ch-entries').querySelectorAll('input:checked')].map(i => i.value.split(',').map(Number));
    const series = key => picked.map(([i, j]) => ({name: `S(${net.port_names[i]}, ${net.port_names[j]})`, x: net.frequency_hz, y: net[key].map(row => row[i][j])}));
    plot($('ch-mag'), series('db'), {yLabel: '|S| · dB'});
    plot($('ch-phase'), series('phase_deg'), {yLabel: 'Phase · degrees'});
    drawDelay(net, picked);
  }
  // Group delay of the chosen entries, from the engine; a newer request replaces an older one.
  let delayVersion = 0;
  const delayStatus = (text, error = false) => { const p = $('ch-gd-status'); p.textContent = text; p.hidden = !text; p.classList.toggle('error', error); };
  async function drawDelay(net, picked) {
    const version = ++delayVersion, entry = active;
    const svg = $('ch-delay'); svg.replaceChildren(); delayStatus('');
    if (!picked.length) return;
    const floor = Number($('ch-gd-floor').value);
    const request = {action: 'network-group-delay', source: entry.viewSource, magnitude_floor: Number.isFinite(floor) && floor >= 0 ? floor : 0,
      entries: picked.slice(0, 16).map(([i, j]) => [net.port_names[i], net.port_names[j]])};
    if (net.basis !== 'single-ended') request.port_map = entry.portMap ?? defaultPortMap(entry.viewNames);
    if (entry.view.renormalized_to) request.renormalize_to = entry.view.renormalized_to;
    try {
      const reply = await transport.run(request);
      if (version !== delayVersion || entry !== active) return;
      plot(svg, reply.group_delay.map(d => ({name: `τg S(${d.output_port}, ${d.input_port})`, x: d.frequency_hz, y: d.group_delay_s.map(v => v === null ? null : v * 1e12)})), {yLabel: 'Group delay · ps'});
      const undefinedCount = reply.group_delay.reduce((n, d) => n + d.group_delay_s.filter(v => v === null).length, 0);
      delayStatus(undefinedCount ? `Group delay is undefined at ${undefinedCount} samples (|S| at or below the floor, or isolated samples); they are not drawn.` : '');
    } catch (error) { if (version === delayVersion) delayStatus(error.message, true); }
  }
  function renderView() {
    const v = active?.view; $('ch-view').hidden = !v; if (!v) return;
    const net = v.network;
    $('ch-view-heading').textContent = active.label;
    $('ch-basis').textContent = net.basis;
    $('ch-summary').textContent = `${net.port_names.length} ports: ${net.port_names.join(', ')}. Reference ${net.reference_ohms.join(', ')} Ω${v.renormalized_to ? ` (changed to ${v.renormalized_to} Ω on request)` : ''}. Engine ${v.engine?.sipi ?? ''}.`;
    const map = active.portMap ?? defaultPortMap(net.port_names);
    for (let i = 0; i < 4; i++) {
      const select = $(`ch-map${i}`);
      select.replaceChildren(...net.port_names.map(n => Object.assign(document.createElement('option'), {value: n, textContent: n})));
      if (map) select.value = map[i];
    }
    const mode = $('ch-mode');
    mode.value = (wantedMode === 'mixed' && !v.mixed) || (wantedMode === 'crosstalk' && !v.crosstalk) ? 'single' : wantedMode;
    entries((mode.value === 'mixed' && v.mixed ? v.mixed : net).port_names);
    const line = active.line;
    $('ch-rlgc').hidden = !line;
    if (line) {
      const names = line.names, cols = [];
      for (const q of ['R_ohm_per_m', 'L_h_per_m', 'G_s_per_m', 'C_f_per_m'])
        for (let i = 0; i < names.length; i++) for (let j = i; j < names.length; j++) cols.push([q, i, j]);
      const unit = {R_ohm_per_m: 'Ω/m', L_h_per_m: 'H/m', G_s_per_m: 'S/m', C_f_per_m: 'F/m'};
      $('ch-rlgc-head').replaceChildren(...['Frequency · GHz', ...cols.map(([q, i, j]) => `${q[0]}(${names[i]}, ${names[j]}) · ${unit[q]}`)].map(t => Object.assign(document.createElement('th'), {scope: 'col', textContent: t})));
      $('ch-rlgc-rows').replaceChildren(...line.frequency_hz.map((f, k) => {
        const tr = document.createElement('tr');
        tr.append(...[(f / 1e9).toPrecision(5), ...cols.map(([q, i, j]) => Number(line[q][k][i][j]).toPrecision(5))].map(t => Object.assign(document.createElement('td'), {textContent: t})));
        return tr;
      }));
    }
    refreshControls(); draw();
  }
  async function view(entry, options = {}) {
    const request = {action: 'network-view', source: entry.viewSource};
    const map = options.portMap ?? entry.portMap ?? defaultPortMap(entry.viewNames);
    if (map) request.port_map = map;
    if (options.renormalize) request.renormalize_to = options.renormalize;
    try { return await transport.run(request); }
    catch (error) { if (map && /equal-reference|port_map/.test(error.message)) { delete request.port_map; return transport.run(request); } throw error; }
  }
  const showLength = () => {
    const length = $('ch-length').value;
    $('ch-length-mark').textContent = Number(length) > 0 ? length + ' mm' : '—';
  };
  $('ch-length').addEventListener('input', showLength);
  $('ch-materials-box').addEventListener('toggle', () => { if ($('ch-materials-box').open && !materials.states().length) root.querySelector('#ch-materials .mat-refresh').click(); });
  showLength();
  $('ch-line-form').addEventListener('submit', event => {
    event.preventDefault();
    run('Extracting the line from the current design…', async current => {
      const match = networks.find(n => n.id === $('ch-match').value);
      const frequency_hz = match ? match.view.network.frequency_hz : linspace(Number($('ch-start').value) * 1e9, Number($('ch-stop').value) * 1e9, Number($('ch-points').value));
      if (frequency_hz.length > MAX_LINE_FREQUENCIES) throw new Error(`The matched grid has ${frequency_hz.length} points; at most ${MAX_LINE_FREQUENCIES} are extracted.`);
      const section = await crossSection();
      const roughness = $('ch-rough').value === 'hammerstad' ? {kind: 'hammerstad', rms_m: Number($('ch-rms').value) * 1e-6} : {kind: 'smooth'};
      // Materials only once the list was opened: an untouched form builds the same document as before.
      const layerMaterials = $('ch-materials-box').open || materials.states().length ? await materials.materials() : {};
      const doc = lineDocument(section.document, {frequency_hz, length_m: Number($('ch-length').value) * 1e-3, reference_ohms: Number($('ch-zref').value),
        conductivity: Number($('ch-sigma').value) * 1e6, roughness, ground_thickness: Number($('ch-ground').value) * 1e-3, materials: layerMaterials});
      const reply = await transport.run({action: 'saved-analyze', text: JSON.stringify(doc),
        ...(section.template ? {_cost: {template: section.template, operation: 'lossy', frequencies: frequency_hz.length}} : {})});
      if (!current()) return;
      const result = reply.execution?.result;
      if (reply.execution?.status !== 'complete' || !result?.network) throw new Error(reply.execution?.error?.message ?? 'The engine returned no line network.');
      const named = Object.keys(doc.materials);
      const entry = {id: `n${networks.length + 1}`, label: `Line ${section.label} · ${(doc.length_m * 1e3).toPrecision(4)} mm${named.length ? ` · materials ${named.join(', ')}` : ''}`, line: result,
        component: {kind: 'transmission-line', document: doc}, viewSource: {network: {...result.network, s: result.network.s}}, viewNames: result.network.port_names};
      entry.view = await view(entry);
      if (!current()) return;
      addNetwork(entry); say(`Line calculated at ${frequency_hz.length} frequencies.`, 'success');
    });
  });
  $('ch-ts-open').addEventListener('click', () => $('ch-ts-file').click());
  $('ch-ts-file').addEventListener('change', () => {
    const file = $('ch-ts-file').files[0]; $('ch-ts-file').value = ''; if (!file) return;
    run(`Reading ${file.name}…`, async current => {
      if (file.size > 4 * 1024 * 1024) throw new Error('Touchstone files must be at most 4 MiB.');
      const ports = touchstonePorts(file.name);
      if (!ports) throw new Error('Name the file .sNp (for example .s4p) so the port count is explicit.');
      const typed = $('ch-names').value.trim();
      const names = typed ? portNames(typed, ports) : Array.from({length: ports}, (_, i) => `p${i + 1}`);
      const touchstone = {text: await file.text(), ports, port_names: names};
      const entry = {id: `n${networks.length + 1}`, label: file.name, component: {kind: 'touchstone', ...touchstone}, viewSource: {touchstone}, viewNames: names};
      entry.view = await view(entry);
      if (!current()) return;
      addNetwork(entry); say(`Opened ${file.name}: ${ports} ports, ${entry.view.network.frequency_hz.length} frequencies.`, 'success');
    });
  });
  const reView = () => {
    if (!active) return;
    const map = [0, 1, 2, 3].map(i => $(`ch-map${i}`).value);
    const renormalize = $('ch-renorm').checked ? Number($('ch-renorm-value').value) : null;
    run('Updating the view…', async current => {
      const options = {portMap: active.view.network.port_names.length === 4 ? map : null, renormalize};
      let refused = null; // the engine's refusal of the port order; the status follows once the fallback view is shown
      const next = await transport.run({action: 'network-view', source: active.viewSource, ...(options.portMap ? {port_map: options.portMap} : {}), ...(renormalize ? {renormalize_to: renormalize} : {})})
        .catch(async error => { if (options.portMap) { refused = error; return transport.run({action: 'network-view', source: active.viewSource, ...(renormalize ? {renormalize_to: renormalize} : {})}); } throw error; });
      if (!current()) return;
      active.view = next; active.portMap = options.portMap; renderView();
      // Every finished view update is counted, so a script can wait for its own update.
      root.dataset.viewUpdates = String(Number(root.dataset.viewUpdates ?? 0) + 1);
      if (refused) say(`${refused.message} Showing single-ended S only.`, 'error'); else say('View updated.', 'success');
    });
  };
  for (let i = 0; i < 4; i++) $(`ch-map${i}`).addEventListener('change', reView);
  $('ch-renorm').addEventListener('change', () => { refreshControls(); reView(); });
  $('ch-renorm-value').addEventListener('change', () => { if ($('ch-renorm').checked) reView(); });
  $('ch-mode').addEventListener('change', () => { wantedMode = $('ch-mode').value; renderView(); });
  $('ch-gd-floor').addEventListener('change', draw);
  $('ch-export').addEventListener('click', () => {
    const v = active?.view; if (!v?.touchstone) return;
    download(exportFileName(active.label, v.extension), v.touchstone);
  });
  function renderCascade() {
    $('ch-cascade-list').replaceChildren(...cascade.map((step, k) => {
      const li = document.createElement('li'); li.append(`${step.entry.label}`);
      if (k > 0) {
        const current = cascadePorts(k), added = step.entry.view.network.port_names;
        const pairs = document.createElement('div'); pairs.className = 'ch-pairs';
        step.pairs.forEach((pair, p) => {
          const a = document.createElement('select'), b = document.createElement('select');
          a.replaceChildren(...current.map(n => Object.assign(document.createElement('option'), {value: n, textContent: n})));
          b.replaceChildren(...added.map(n => Object.assign(document.createElement('option'), {value: n, textContent: n})));
          a.value = pair[0]; b.value = pair[1];
          a.addEventListener('change', () => { pair[0] = a.value; renderCascade(); }); b.addEventListener('change', () => { pair[1] = b.value; renderCascade(); });
          const row = document.createElement('div'); row.append(a, ' ↔ ', b); pairs.append(row);
        });
        const more = Object.assign(document.createElement('button'), {type: 'button', textContent: 'Add pair'});
        more.addEventListener('click', () => { step.pairs.push([current[0], added[0]]); renderCascade(); });
        li.append(pairs, more);
        try { joinLayout(current, added, step.pairs, `n${k + 1}`); } catch (error) { li.append(Object.assign(document.createElement('p'), {className: 'hint error', textContent: error.message})); }
      }
      return li;
    }));
    refreshControls();
  }
  function cascadePorts(k) {
    let ports = cascade[0].entry.view.network.port_names;
    for (let i = 1; i < k; i++) ports = joinLayout(ports, cascade[i].entry.view.network.port_names, cascade[i].pairs, `n${i + 1}`);
    return ports;
  }
  $('ch-add').addEventListener('click', () => {
    if (!active?.component) return;
    const names = active.view.network.port_names;
    let pairs = [];
    if (cascade.length) {
      // Suggest far ports of the chain to near ports of the new network, by position; editable.
      const current = cascadePorts(cascade.length);
      const far = current.filter(n => /(^|:)far/.test(n)), near = names.filter(n => /^near/.test(n));
      pairs = far.length && far.length === near.length ? far.map((n, i) => [n, near[i]]) : [[current.at(-1), names[0]]];
    }
    cascade.push({entry: active, pairs}); renderCascade(); say(`${active.label} added to the cascade as network ${cascade.length}.`, 'success');
  });
  $('ch-cascade-clear').addEventListener('click', () => { cascade.length = 0; renderCascade(); });
  $('ch-cascade-run').addEventListener('click', () => run('Calculating the cascade…', async current => {
    const joins = cascade.slice(1).map((step, i) => ({pairs: step.pairs, names: joinLayout(cascadePorts(i + 1), step.entry.view.network.port_names, step.pairs, `n${i + 2}`)}));
    const doc = assemblyDocument(cascade.map(s => s.entry.component), joins);
    const reply = await transport.run({action: 'saved-analyze', text: JSON.stringify(doc)});
    if (!current()) return;
    const result = reply.execution?.result;
    if (reply.execution?.status !== 'complete' || !result?.network) throw new Error(reply.execution?.error?.message ?? 'The engine returned no cascade network.');
    const entry = {id: `n${networks.length + 1}`, label: `Cascade of ${cascade.length}`, component: null, assembly: doc,
      viewSource: {network: result.network}, viewNames: result.network.port_names};
    entry.view = await view(entry);
    if (!current()) return;
    addNetwork(entry); say(`Cascade calculated: ${result.network.port_names.length} ports.`, 'success');
  }));
  const modelOf = n => n.component ?? (n.assembly ? {kind: 'network-assembly', document: n.assembly} : null);
  const comparison = mountComparison($('ch-compare-root'), {transport, plot, download,
    measuredOptions: () => networks.filter(n => n.component?.kind === 'touchstone').map(n => ({id: n.id, label: n.label, network: n.component, ports: n.viewNames, fileName: n.label})),
    modelOptions: () => networks.filter(modelOf).map(n => ({id: n.id, label: n.label, model: modelOf(n), ports: n.viewNames}))});
  // Channels for module 3: Touchstone files as opened; lines and cascades as the engine's
  // own Touchstone text of their single-ended network (17 significant digits, no re-solve).
  async function touchstoneOf(n) {
    if (n.component?.kind === 'touchstone') return n.component;
    const reply = await transport.run({action: 'network-view', source: n.viewSource});
    return {kind: 'touchstone', text: reply.touchstone, ports: n.viewNames.length, port_names: [...n.viewNames]};
  }
  return {networks: () => networks.map(n => ({label: n.label, ports: n.view.network.port_names})),
    sources: () => networks.map(n => ({id: n.id, label: n.label, ports: [...n.viewNames], frequency_hz: n.view.network.frequency_hz, network: () => touchstoneOf(n)}))};
}
