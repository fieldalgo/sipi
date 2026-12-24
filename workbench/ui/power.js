// Module 4, power delivery: a saved sipi.pdn/1 document (one plane pair, decoupling
// capacitors, a regulator and a target impedance) run by the engine with the same request
// as `sipi run`. The page builds the document, draws |Z| of every load against the
// target, lists the violation bands and shows the engine's notes and diagnostics in its
// own words with a guidance line in the interface language. Every number comes from the
// engine; nothing is estimated here except the device cost class.

export const PDN_SCHEMA = 'sipi.pdn/1';
export const ROLES = ['load', 'decap', 'vrm', 'open'];
// The engine's budgets (sipi.pdn): defaults and the largest values a document may ask for.
export const BUDGET_DEFAULTS = {max_nodes: 30000, max_modes: 400, max_ports: 100, max_frequencies: 5000};
export const BUDGET_LIMITS = {max_nodes: 50000, max_modes: 400, max_ports: 100, max_frequencies: 5000};
// ports² × the most frequencies a run may hold: refused above these before any mesh.
export const MAX_WORK_VALUES = 12_500_000, MAX_NETWORK_VALUES = 500_000;
const C0 = 299792458;

const g = v => String(Number(Number(v).toPrecision(12)));
const num = (text, what) => {
  const value = Number(String(text).trim());
  if (String(text).trim() === '' || !Number.isFinite(value)) throw new Error(`Enter a number for ${what}.`);
  return value;
};
const optional = (text, what) => String(text ?? '').trim() === '' ? null : num(text, what);

// A new document: the engine's documented example (100 × 80 mm pair with a hole, a load,
// a 1 µF capacitor and a regulator, 10 kHz to 1 GHz) with the switches the engine session
// recommends for new documents: resonance seeds, minima, no plane network, violation details.
export function defaultPowerState() {
  return {
    outline: '0, 0\n100, 0\n100, 80\n0, 80', holes: 'circle 75 20 5 32',
    separation_um: '100', dielectric: 'wideband', eps_r: '4.2', tan_delta: '0.02', reference_ghz: '1', low_hz: '1000', high_hz: '1e12', dielectric_doc: null,
    conductivity: '5.8e7', thickness_um: '35', surface: 'finite',
    ports: [
      {name: 'ic', shape: 'square', x: '20', y: '20', size: '2', role: 'load'},
      {name: 'c1', shape: 'square', x: '26', y: '20', size: '2', role: 'decap', c_uf: '1', esr_mohm: '10', esl_nh: '0.5', mount_nh: '0.3'},
      {name: 'vrm', shape: 'square', x: '90', y: '70', size: '2', role: 'vrm', r_mohm: '2', l_nh: '20'},
    ],
    target: 'ripple', voltage: '1', ripple_pct: '5', step_a: '2', target_mohm: '25', band_low: '1e4', band_high: '1e8',
    method: 'modal', grid: 'log', start_hz: '1e4', stop_hz: '1e9', points: '200', frequency_list: null,
    mode_ratio: '3', cells: '20', lobes: '8', edge_mm: '', far_mm: '', grade: '0.15',
    max_added: '1000', refine_tol: '0.01', seeds: 'on', minima: 'on',
    output: 'set', plane_network: false, details: true,
    max_nodes: '30000', max_modes: '400', max_ports: '100', max_frequencies: '5000', reference: '50',
  };
}

// Shapes in millimetres: "x, y" lines (a polygon), "circle x y r [segments]",
// "rect x0 y0 x1 y1" or "polygon x1 y1 x2 y2 x3 y3 …".
export function parseShape(text, what) {
  const lines = String(text).split('\n').map(l => l.trim()).filter(Boolean);
  if (!lines.length) throw new Error(`Enter the ${what}.`);
  const words = lines[0].split(/[\s,]+/);
  const mm = (v, k) => num(v, `${what} (value ${k + 1})`) / 1e3;
  if (words[0] === 'circle') {
    if (lines.length !== 1 || words.length < 4 || words.length > 5) throw new Error(`Write the ${what} as “circle x y radius [segments]”.`);
    return {circle: {center: [mm(words[1], 0), mm(words[2], 1)], radius_m: mm(words[3], 2), segments: words[4] ? Math.round(num(words[4], `${what} segments`)) : 32}};
  }
  if (words[0] === 'rect') {
    if (lines.length !== 1 || words.length !== 5) throw new Error(`Write the ${what} as “rect x0 y0 x1 y1”.`);
    const [x0, y0, x1, y1] = words.slice(1).map(mm);
    return {polygon: [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]};
  }
  const values = (words[0] === 'polygon' ? words.slice(1) : lines.flatMap(l => l.split(/[\s,]+/))).map(mm);
  if (values.length < 6 || values.length % 2) throw new Error(`The ${what} needs at least three x, y points.`);
  const points = [];
  for (let k = 0; k < values.length; k += 2) points.push([values[k], values[k + 1]]);
  return {polygon: points};
}
export const parseHoles = text => String(text).split('\n').map(l => l.trim()).filter(Boolean).map((line, k) => parseShape(line, `hole ${k + 1}`));
// Text of a saved shape, the inverse of parseShape (millimetres).
export function shapeText(shape, {lines = true} = {}) {
  if (shape.circle) return `circle ${g(shape.circle.center[0] * 1e3)} ${g(shape.circle.center[1] * 1e3)} ${g(shape.circle.radius_m * 1e3)} ${shape.circle.segments}`;
  const p = shape.polygon.map(([x, y]) => [g(x * 1e3), g(y * 1e3)]);
  return lines ? p.map(q => q.join(', ')).join('\n') : 'polygon ' + p.flat().join(' ');
}

// A port patch: a square or a circle centred at (x, y), or a saved shape kept as it was.
export function portShape(row) {
  if (row.shape === 'custom') return row.raw;
  const x = num(row.x, `port ${row.name} x`) / 1e3, y = num(row.y, `port ${row.name} y`) / 1e3, size = num(row.size, `port ${row.name} size`) / 1e3;
  if (row.shape === 'circle') return {circle: {center: [x, y], radius_m: size / 2, segments: Math.round(num(row.segments ?? '16', `port ${row.name} segments`))}};
  const h = size / 2;
  return {polygon: [[x - h, y - h], [x + h, y - h], [x + h, y + h], [x - h, y + h]]};
}
export function portModel(row) {
  const what = k => `port ${row.name} ${k}`;
  if (row.role === 'decap') return {capacitance_f: num(row.c_uf, what('C')) / 1e6, esr_ohms: num(row.esr_mohm, what('ESR')) / 1e3,
    esl_h: num(row.esl_nh, what('ESL')) / 1e9, mounting_inductance_h: num(row.mount_nh, what('mounting L')) / 1e9};
  if (row.role === 'vrm') return {resistance_ohms: num(row.r_mohm, what('R')) / 1e3, inductance_h: num(row.l_nh, what('L')) / 1e9};
  return null;
}
export function logGrid(start, stop, points) {
  if (!(start > 0 && stop > start && Number.isInteger(points) && points >= 2)) throw new Error('Enter a start above 0 Hz, a higher stop and at least 2 points.');
  const a = Math.log10(start), b = Math.log10(stop);
  return Array.from({length: points}, (_, k) => k === 0 ? start : k === points - 1 ? stop : 10 ** (a + (b - a) * k / (points - 1)));
}
export function dielectricDocument(s) {
  if (s.dielectric === 'kept') return s.dielectric_doc;
  const built = s.dielectric === 'constant' ? {schema: 'sipi.dielectric/1', kind: 'constant', parameters: {eps_r: num(s.eps_r, 'εr'), tan_delta: num(s.tan_delta, 'tan δ')}}
    : {schema: 'sipi.dielectric/1', kind: 'wideband', parameters: {eps_ref: num(s.eps_r, 'εr'), tan_delta_ref: num(s.tan_delta, 'tan δ'),
      reference_hz: num(s.reference_ghz, 'the reference frequency') * 1e9, low_hz: num(s.low_hz, 'the model’s low frequency'), high_hz: num(s.high_hz, 'the model’s high frequency')}};
  // An opened material file (Open material…) is saved again with its own numbers.
  return s.material_source?.kind === built.kind ? reconcile(built, s.material_source) : built;
}
// Form state with a sipi.dielectric/1 material file applied (constant and wideband are edited;
// other kinds are kept as opened). Only scalar materials describe a plane pair.
export function withMaterial(s, doc) {
  if (doc?.schema !== 'sipi.dielectric/1') throw new Error('A plane pair needs a sipi.dielectric/1 material.');
  const p = doc.parameters, out = {...s, material_source: structuredClone(doc)};
  if (doc.kind === 'constant') return {...out, dielectric: 'constant', eps_r: g(p.eps_r), tan_delta: g(p.tan_delta), dielectric_doc: null};
  if (doc.kind === 'wideband') return {...out, dielectric: 'wideband', eps_r: g(p.eps_ref), tan_delta: g(p.tan_delta_ref),
    reference_ghz: g(p.reference_hz / 1e9), low_hz: g(p.low_hz), high_hz: g(p.high_hz), dielectric_doc: null};
  return {...out, dielectric: 'kept', dielectric_doc: structuredClone(doc)};
}

// Values shown with 12 significant digits: where the form still shows a saved value, the
// saved number itself is kept, so an opened document is written back byte for byte.
export const SAME_VALUE = 1e-10;
export function reconcile(built, source) {
  if (typeof built === 'number' && typeof source === 'number')
    return Math.abs(built - source) <= SAME_VALUE * Math.max(Math.abs(built), Math.abs(source)) ? source : built;
  if (Array.isArray(built) && Array.isArray(source)) return built.length === source.length ? built.map((v, k) => reconcile(v, source[k])) : built;
  if (built && source && typeof built === 'object' && typeof source === 'object' && !Array.isArray(built) && !Array.isArray(source))
    return Object.fromEntries(Object.entries(built).map(([k, v]) => [k, k in source ? reconcile(v, source[k]) : v]));
  return built;
}
// The sipi.pdn/1 document of the form state (display units → SI).
export function pdnDocument(s) {
  const built = buildDocument(s);
  return s.source ? reconcile(built, s.source) : built;
}
function buildDocument(s) {
  const frequency = s.grid === 'kept' ? s.frequency_list : logGrid(num(s.start_hz, 'the start frequency'), num(s.stop_hz, 'the stop frequency'), Math.round(num(s.points, 'the point count')));
  const band = String(s.band_low).trim() === '' && String(s.band_high).trim() === '' ? null : [num(s.band_low, 'the band start'), num(s.band_high, 'the band end')];
  const target = s.target === 'none' ? null
    : s.target === 'impedance' ? {kind: 'impedance', impedance_ohms: num(s.target_mohm, 'the target impedance') / 1e3, frequency_hz: band}
    : {kind: 'ripple', voltage_v: num(s.voltage, 'the supply voltage'), ripple: num(s.ripple_pct, 'the ripple') / 100, current_step_a: num(s.step_a, 'the current step'), frequency_hz: band};
  const refinement = {max_added_frequencies: Math.round(num(s.max_added, 'the added-frequency limit')), tolerance: num(s.refine_tol, 'the refinement tolerance')};
  // Optional switches: written only when set, so opened documents keep their bytes.
  if (s.seeds !== 'absent') refinement.seed_resonances = s.seeds === 'on';
  if (s.minima !== 'absent') refinement.minima = target !== null && s.minima === 'on';
  const sigma = optional(s.conductivity, 'the conductivity');
  return {
    schema: PDN_SCHEMA,
    plane_pair: {outline: parseShape(s.outline, 'outline'), holes: parseHoles(s.holes), separation_m: num(s.separation_um, 'the separation') / 1e6,
      dielectric: dielectricDocument(s),
      conductor: {conductivity_s_per_m: sigma, thickness_m: num(s.thickness_um, 'the copper thickness') / 1e6, surface_impedance: s.surface}},
    ports: s.ports.map(row => ({name: String(row.name).trim(), shape: portShape(row), role: row.role, model: portModel(row)})),
    frequency_hz: frequency, target,
    solver: {method: s.method, mode_ratio: num(s.mode_ratio, 'the mode ratio'), cells_per_wavelength: num(s.cells, 'cells per wavelength'), cavity_lobes: num(s.lobes, 'cavity lobes'),
      mesh: {edge_size_m: optional(s.edge_mm, 'the port edge size') === null ? null : num(s.edge_mm, 'the port edge size') / 1e3,
        far_size_m: optional(s.far_mm, 'the largest edge') === null ? null : num(s.far_mm, 'the largest edge') / 1e3, grade: num(s.grade, 'the mesh grade')}},
    refinement,
    budgets: {max_nodes: Math.round(num(s.max_nodes, 'the node budget')), max_modes: Math.round(num(s.max_modes, 'the mode budget')),
      max_ports: Math.round(num(s.max_ports, 'the port budget')), max_frequencies: Math.round(num(s.max_frequencies, 'the frequency budget'))},
    reference_ohms: num(s.reference, 'the reference impedance'),
    ...(s.output === 'set' ? {output: {plane_network: Boolean(s.plane_network), violation_details: Boolean(s.details)}} : {}),
  };
}

// A port row of a saved port: a centred square or circle, else the shape kept as it is.
function portRow(port) {
  const row = {name: port.name, role: port.role};
  const p = port.shape.polygon;
  if (port.shape.circle) Object.assign(row, {shape: 'circle', x: g(port.shape.circle.center[0] * 1e3), y: g(port.shape.circle.center[1] * 1e3),
    size: g(port.shape.circle.radius_m * 2e3), segments: String(port.shape.circle.segments)});
  else {
    const xs = p.map(q => q[0]), ys = p.map(q => q[1]);
    const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    // A square only when the displayed values rebuild exactly the saved vertices.
    const shown = {shape: 'square', name: port.name, x: g((x0 + x1) / 2 * 1e3), y: g((y0 + y1) / 2 * 1e3), size: g((x1 - x0) * 1e3)};
    const near = (a, b) => Math.abs(a - b) <= 1e-9 * (x1 - x0);
    const square = p.length === 4 && portShape(shown).polygon.every((q, k) => near(q[0], p[k][0]) && near(q[1], p[k][1]));
    if (square) Object.assign(row, shown);
    else Object.assign(row, {shape: 'custom', raw: port.shape, x: g((x0 + x1) / 2 * 1e3), y: g((y0 + y1) / 2 * 1e3), size: g(Math.max(x1 - x0, y1 - y0) * 1e3)});
  }
  if (port.role === 'decap') Object.assign(row, {c_uf: g(port.model.capacitance_f * 1e6), esr_mohm: g(port.model.esr_ohms * 1e3), esl_nh: g(port.model.esl_h * 1e9), mount_nh: g(port.model.mounting_inductance_h * 1e9)});
  if (port.role === 'vrm') Object.assign(row, {r_mohm: g(port.model.resistance_ohms * 1e3), l_nh: g(port.model.inductance_h * 1e9)});
  return row;
}
// Is a frequency list the log grid the form would make from its ends and count?
function isLogGrid(f) {
  if (f.length < 2) return false;
  const grid = logGrid(f[0], f.at(-1), f.length);
  return grid.every((v, k) => v === f[k]);
}
// The form state of a saved document: every value as written, including its optional
// switches (absent stays absent), so that saving it again gives the same document.
export function stateFromDocument(doc) {
  const s = {...defaultPowerState(), source: structuredClone(doc)}, plane = doc.plane_pair, d = plane.dielectric, t = doc.target, sol = doc.solver, r = doc.refinement;
  Object.assign(s, {
    outline: shapeText(plane.outline), holes: plane.holes.map(h => shapeText(h, {lines: false})).join('\n'),
    separation_um: g(plane.separation_m * 1e6),
    conductivity: plane.conductor.conductivity_s_per_m === null ? '' : g(plane.conductor.conductivity_s_per_m), thickness_um: g(plane.conductor.thickness_m * 1e6),
    surface: plane.conductor.surface_impedance, ports: doc.ports.map(portRow),
    method: sol.method, mode_ratio: g(sol.mode_ratio), cells: g(sol.cells_per_wavelength), lobes: g(sol.cavity_lobes),
    edge_mm: sol.mesh.edge_size_m === null ? '' : g(sol.mesh.edge_size_m * 1e3), far_mm: sol.mesh.far_size_m === null ? '' : g(sol.mesh.far_size_m * 1e3), grade: g(sol.mesh.grade),
    max_added: String(r.max_added_frequencies), refine_tol: g(r.tolerance),
    seeds: 'seed_resonances' in r ? (r.seed_resonances ? 'on' : 'off') : 'absent', minima: 'minima' in r ? (r.minima ? 'on' : 'off') : 'absent',
    output: doc.output ? 'set' : 'absent', plane_network: doc.output ? doc.output.plane_network : true, details: doc.output ? doc.output.violation_details : false,
    max_nodes: String(doc.budgets.max_nodes), max_modes: String(doc.budgets.max_modes), max_ports: String(doc.budgets.max_ports), max_frequencies: String(doc.budgets.max_frequencies),
    reference: g(doc.reference_ohms),
  });
  if (d.kind === 'constant') Object.assign(s, {dielectric: 'constant', eps_r: g(d.parameters.eps_r), tan_delta: g(d.parameters.tan_delta), dielectric_doc: null});
  else if (d.kind === 'wideband') Object.assign(s, {dielectric: 'wideband', eps_r: g(d.parameters.eps_ref), tan_delta: g(d.parameters.tan_delta_ref),
    reference_ghz: g(d.parameters.reference_hz / 1e9), low_hz: g(d.parameters.low_hz), high_hz: g(d.parameters.high_hz), dielectric_doc: null});
  else Object.assign(s, {dielectric: 'kept', dielectric_doc: d});
  const f = doc.frequency_hz;
  if (isLogGrid(f)) Object.assign(s, {grid: 'log', start_hz: g(f[0]), stop_hz: g(f.at(-1)), points: String(f.length), frequency_list: null});
  else Object.assign(s, {grid: 'kept', frequency_list: [...f], start_hz: g(f[0]), stop_hz: g(f.at(-1)), points: String(f.length)});
  if (t === null) s.target = 'none';
  else {
    s.band_low = t.frequency_hz ? g(t.frequency_hz[0]) : ''; s.band_high = t.frequency_hz ? g(t.frequency_hz[1]) : '';
    if (t.kind === 'impedance') Object.assign(s, {target: 'impedance', target_mohm: g(t.impedance_ohms * 1e3)});
    else Object.assign(s, {target: 'ripple', voltage: g(t.voltage_v), ripple_pct: g(t.ripple * 100), step_a: g(t.current_step_a)});
  }
  return s;
}
export const targetOhms = t => !t ? null : t.kind === 'impedance' ? t.impedance_ohms : t.voltage_v * t.ripple / t.current_step_a;

// Sizes known before any mesh, as the engine checks them: ports² × the most frequencies.
export function workValues(doc) {
  const f = doc.frequency_hz, band = doc.target?.frequency_hz;
  const ends = band ? band.filter(x => f[0] < x && x < f.at(-1) && !f.includes(x)).length : 0;
  const most = Math.min(f.length + ends + doc.refinement.max_added_frequencies, doc.budgets.max_frequencies);
  const values = doc.ports.length ** 2 * most, network = !doc.output || doc.output.plane_network;
  return {most, values, refused: values > MAX_WORK_VALUES || (network && values > MAX_NETWORK_VALUES), network};
}
// Largest outline extent (m), as the engine's default far size uses it.
function extent(shape) {
  if (shape.circle) return 2 * shape.circle.radius_m;
  const xs = shape.polygon.map(p => p[0]), ys = shape.polygon.map(p => p[1]);
  return Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys));
}
function epsReal(d) {
  if (d.kind === 'constant') return d.parameters.eps_r;
  if (d.kind === 'wideband') return d.parameters.eps_ref;
  return 4;   // a kept model: a typical board value, for the cost class only
}
// Device cost class (the hand-off on phones). Anchors, measured under Pyodide: the 5-port
// example (100 mm at 1 GHz, εr 4.2: 0.68 wavelengths across, 5822 nodes, 14 modes) ran in
// 1.3–1.8 s; the same pair to 3 GHz (2.05 wavelengths, 31,246 nodes, 103 modes, 400
// frequencies) took 5.0 s to mesh and 15.9 s for modes and sweep with a 0.58 GB heap.
// Mesh and mode count grow with the square of the electrical size, so the class turns
// heavy above 1.2 wavelengths (between the anchors), for the direct method above 100
// factorizations, from 30 ports, for an explicit far size under half the default, and
// whenever the engine would refuse the run for its size.
export const HEAVY_WAVELENGTHS = 1.2, HEAVY_DIRECT_SOLVES = 100, HEAVY_PORTS = 30;
export function pdnCost(doc) {
  try {
    const size = extent(doc.plane_pair.outline), top = doc.frequency_hz.at(-1);
    const wavelengths = size * top * Math.sqrt(epsReal(doc.plane_pair.dielectric)) / C0;
    const work = workValues(doc), reasons = [];
    const method = doc.solver.method;
    if (method !== 'cavity' && wavelengths > HEAVY_WAVELENGTHS) reasons.push('size');
    if (method === 'direct' && work.most > HEAVY_DIRECT_SOLVES) reasons.push('direct');
    if (doc.ports.length >= HEAVY_PORTS) reasons.push('ports');
    const far = doc.solver.mesh.far_size_m;
    if (method !== 'cavity' && far !== null && far < size / 30 / 2) reasons.push('mesh');
    if (work.refused) reasons.push('refused');
    return {cost: reasons.length ? 'heavy' : 'light', wavelengths, reasons, work};
  } catch { return {cost: 'light', wavelengths: null, reasons: [], work: null}; }
}
export const pdnCostClass = doc => pdnCost(doc).cost;

// |Z| of each load (the diagonal of load_impedance_ohms, F × L × L as real and imag).
export function loadMagnitudes(result) {
  const z = result.load_impedance_ohms;
  return result.load_ports.map((name, k) => ({name, values: z.real.map((row, f) => Math.hypot(row[k][k], z.imag[f][k][k]))}));
}
// |Z(f)| of each bare-plane port by itself (the diagonal of the plane pair's Z), from the
// adapter's plane files: the bare planes without any capacitor, regulator or load.
export function planeMagnitudes(plane) {
  const z = plane.z_ohms;
  return plane.port_names.map((name, k) => ({name, values: z.real.map((row, f) => Math.hypot(row[k][k], z.imag[f][k][k]))}));
}
// File name of the bare planes' Touchstone file: sipi-plane-pair.sNp, N the port count.
export const planeFileName = plane => 'sipi-plane-pair.' + plane.extension;
// Violation rows of the target assessment, one per band (details when listed).
export function violationRows(target) {
  if (!target) return [];
  return target.checks.flatMap(c => c.violations_hz.map(([low, high], k) => {
    const d = c.violation_details?.[k];
    return {port: c.port, low_hz: low, high_hz: high, samples: d?.samples ?? null, widest_gap: d?.widest_gap ?? null, minimum_ohms: d?.minimum_ohms ?? null, dips: d?.dips ?? null};
  }));
}
// Engine warnings and notes: their kind, for a guidance line in the interface language.
export function diagnosticKind(text) {
  if (/^the impedance is not passive/.test(text)) return 'passivity';
  if (/Kramers-Kronig/.test(text)) return 'kk';
  if (/^the skin depth exceeds/.test(text)) return 'skin';
  if (/^port .* of the shortest wavelength/.test(text)) return 'port';
  if (/^Only the frequency samples are judged/.test(text)) return 'samples';
  return null;
}
export const DIAGNOSTIC_GUIDANCE = {
  passivity: 'Passivity: the plane impedance gains energy at some frequency; refine the mesh or check the dielectric model. Nothing is repaired.',
  kk: 'Causality: a constant loss tangent is not causal over a wide band; a wideband (Djordjevic–Sarkar) dielectric removes this mismatch.',
  skin: 'Copper thickness: below this frequency the skin-depth law understates the plane resistance; choose the finite-thickness model.',
  port: 'Port size: the patch is no longer small against the wavelength, so its averaged voltage stops being one port voltage; use a smaller patch.',
  samples: 'Only the samples are judged: a dip narrower than the band’s widest gap that no sample shows is not excluded.',
};
const freqText = hz => hz >= 1e9 ? `${g(hz / 1e9)} GHz` : hz >= 1e6 ? `${g(hz / 1e6)} MHz` : hz >= 1e3 ? `${g(hz / 1e3)} kHz` : `${g(hz)} Hz`;
export const formatFrequency = hz => freqText(Number(Number(hz).toPrecision(4)));
export function formatBand(low, high) {
  const start = formatFrequency(low), end = formatFrequency(high);
  if (low === high) return start;
  if (start === end) return freqText(low) + ' – ' + freqText(high);
  return start + ' – ' + end;
}
export const formatOhms = ohms => Math.abs(ohms) < 1 ? `${Number((ohms * 1e3).toPrecision(4))} mΩ` : `${Number(ohms.toPrecision(4))} Ω`;

// Log-log line plot of |Z| with the target drawn over its band.
function svgNode(name, attrs, text) {
  const e = document.createElementNS('http://www.w3.org/2000/svg', name);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}
const COLORS = ['#1f6feb', '#c2410c', '#15803d', '#7c3aed', '#be185d', '#0e7490'];
export function logLogPlot(svg, frequency, series, target, selectedBand = null) {
  const W = 760, H = 320, L = 70, R = 12, T = 12, B = 40;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.replaceChildren();
  const ys = series.flatMap(s => s.values).filter(v => v > 0 && Number.isFinite(v));
  if (target) ys.push(target.ohms);
  if (!frequency.length || !ys.length) return;
  const lx0 = Math.floor(Math.log10(frequency[0])), lx1 = Math.ceil(Math.log10(frequency.at(-1)));
  const ly0 = Math.floor(Math.log10(Math.min(...ys))), ly1 = Math.max(Math.ceil(Math.log10(Math.max(...ys))), ly0 + 1);
  const X = f => L + (Math.log10(f) - lx0) / Math.max(lx1 - lx0, 1) * (W - L - R), Y = v => T + (ly1 - Math.log10(v)) / (ly1 - ly0) * (H - T - B);
  svg.append(svgNode('rect', {x: L, y: T, width: W - L - R, height: H - T - B, class: 'plot-frame'}));
  if (selectedBand) {
    const start = X(selectedBand.low_hz), end = X(selectedBand.high_hz);
    // Keep a single violating sample visible without implying a frequency interval.
    svg.append(start === end
      ? svgNode('line', {x1: start, x2: start, y1: T, y2: H - B, class: 'pi-band-point'})
      : svgNode('rect', {x: start, y: T, width: end - start, height: H - T - B, class: 'pi-band-range'}));
  }
  for (let e = lx0; e <= lx1; e++) {
    svg.append(svgNode('line', {x1: X(10 ** e), x2: X(10 ** e), y1: T, y2: H - B, class: 'plot-grid'}));
    svg.append(svgNode('text', {x: X(10 ** e), y: H - B + 16, class: 'plot-tick', 'text-anchor': 'middle'}, freqText(10 ** e)));
  }
  for (let e = ly0; e <= ly1; e++) {
    svg.append(svgNode('line', {x1: L, x2: W - R, y1: Y(10 ** e), y2: Y(10 ** e), class: 'plot-grid'}));
    svg.append(svgNode('text', {x: L - 6, y: Y(10 ** e) + 4, class: 'plot-tick', 'text-anchor': 'end'}, formatOhms(10 ** e)));
  }
  svg.append(svgNode('text', {x: (L + W - R) / 2, y: H - 6, class: 'plot-label', 'text-anchor': 'middle'}, 'Frequency'));
  svg.append(svgNode('text', {x: 14, y: T + (H - T - B) / 2, class: 'plot-label', transform: `rotate(-90 14 ${T + (H - T - B) / 2})`, 'text-anchor': 'middle'}, '|Z|'));
  series.forEach((s, i) => {
    const points = frequency.map((f, k) => s.values[k] > 0 ? `${X(f)},${Y(s.values[k])}` : null).filter(Boolean);
    svg.append(svgNode('polyline', {points: points.join(' '), fill: 'none', stroke: COLORS[i % COLORS.length], 'stroke-width': selectedBand?.port === s.name ? 3.5 : 2, 'data-load': s.name, opacity: !selectedBand || selectedBand.port === s.name ? 1 : 0.35}));
    svg.append(svgNode('text', {x: L + 8 + (i % 4) * 170, y: T + 16 + Math.floor(i / 4) * 16, fill: COLORS[i % COLORS.length], class: 'plot-legend'}, `|Z| at ${s.name}`));
  });
  if (target) {
    const [a, b] = target.band ?? [frequency[0], frequency.at(-1)];
    svg.append(svgNode('line', {x1: X(a), x2: X(b), y1: Y(target.ohms), y2: Y(target.ohms), stroke: '#b91c1c', 'stroke-width': 2, 'stroke-dasharray': '6 4', class: 'pi-target-line'}));
    svg.append(svgNode('text', {x: W - R - 6, y: Y(target.ohms) - 6, fill: '#b91c1c', class: 'plot-legend', 'text-anchor': 'end'}, `Target ${formatOhms(target.ohms)}`));
  }
}

// Show the editable outline, holes and copper patches in their shared coordinate system.
function drawPlaneLayout(svg, legend, state) {
  svg.replaceChildren();
  legend.replaceChildren();
  try {
    const outline = parseShape(state.outline, 'outline');
    const holes = parseHoles(state.holes);
    const ports = state.ports.map(portShape);
    const bounds = shape => {
      if (shape.circle) {
        const {center: [x, y], radius_m: r} = shape.circle;
        if (!(r > 0)) throw new Error('circle radius');
        return [x - r, y - r, x + r, y + r];
      }
      const xs = shape.polygon.map(p => p[0]), ys = shape.polygon.map(p => p[1]);
      return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
    };
    const [left, bottom, right, top] = bounds(outline);
    if (!(right > left && top > bottom)) throw new Error('empty outline');
    const scale = Math.min(454 / (right - left), 178 / (top - bottom));
    const X = x => 280 + (x - (left + right) / 2) * scale;
    const Y = y => 109 - (y - (bottom + top) / 2) * scale;
    function patch(shape, className) {
      if (shape.circle) {
        const {center: [x, y], radius_m: r} = shape.circle;
        if (!(r > 0)) throw new Error('circle radius');
        return svgNode('circle', {cx: X(x), cy: Y(y), r: r * scale, class: className});
      }
      return svgNode('polygon', {points: shape.polygon.map(([x, y]) => X(x) + ',' + Y(y)).join(' '), class: className});
    }
    svg.append(patch(outline, 'plane-board'), ...holes.map(h => patch(h, 'plane-hole')));
    const roles = {load: 'Load', decap: 'Capacitor', vrm: 'Regulator', open: 'Open'};
    ports.forEach((shape, index) => {
      const row = state.ports[index];
      svg.append(patch(shape, 'plane-port role-' + row.role));
      const [x0, y0, x1, y1] = bounds(shape);
      const x = X((x0 + x1) / 2), y = Y((y0 + y1) / 2);
      svg.append(svgNode('circle', {cx: x, cy: y, r: 5.5, class: 'port-ring role-' + row.role}));
      if (ports.length <= 8) {
        const name = String(row.name);
        const label = svgNode('text', {x, y: y + (index % 2 ? 20 : -12), class: 'port-label'}, name.length > 16 ? name.slice(0, 15) + '…' : name);
        label.setAttribute('data-i18n-skip', '');
        svg.append(label);
      }
      const button = Object.assign(document.createElement('button'), {type: 'button', className: 'port-key role-' + row.role});
      button.dataset.port = String(index);
      const name = Object.assign(document.createElement('strong'), {textContent: row.name});
      name.setAttribute('data-i18n-skip', '');
      button.append(name, Object.assign(document.createElement('span'), {textContent: roles[row.role]}));
      legend.append(button);
    });
    svg.append(svgNode('text', {x: 280, y: 222, class: 'art-label'}, g((right-left)*1000) + ' × ' + g((top-bottom)*1000) + ' mm'));
  } catch {
    svg.replaceChildren(svgNode('text', {x: 280, y: 116, class: 'art-label'}, 'Check the outline and port coordinates.'));
    legend.replaceChildren();
  }
}

export function mountPower(root, {transport, cancel, download}) {
  const field = (label, id, attrs = '') => `<label>${label}<input id="${id}" type="text" inputmode="decimal" autocomplete="off" ${attrs}></label>`;
  root.innerHTML = `<section class="power" id="pi-panel" aria-labelledby="pi-heading">
    <h1 id="pi-heading" class="analysis-title">Power delivery network</h1>
    <div class="analysis-layout">
      <section class="analysis-canvas" aria-labelledby="pi-figure-title">
        <h2 id="pi-figure-title">Plane and port layout</h2>
        <div class="analysis-grid"><svg class="analysis-art" id="pi-plan" viewBox="0 0 560 230" role="img" aria-labelledby="pi-figure-title"></svg></div>
        <div class="analysis-ports" id="pi-legend"></div>
        <p id="pi-status" class="status" role="status" aria-live="polite">Describe the plane pair and its ports, then calculate.</p>
        <section id="pi-bands" aria-labelledby="pi-bands-heading" hidden>
          <h3 id="pi-bands-heading" role="status"></h3><div id="pi-band-buttons"></div>
        </section>
      </section>
      <section class="analysis-inspector">
    <h3>Target impedance</h3>
    <div class="fields">
      <label>Target<select id="pi-target"><option value="ripple">From supply ripple</option><option value="impedance">Impedance</option><option value="none">None</option></select></label>
      ${field('Supply · V', 'pi-voltage')}${field('Ripple · %', 'pi-ripple')}${field('Current step · A', 'pi-step')}${field('Target · mΩ', 'pi-target-mohm')}
      </div><details class="analysis-advanced"><summary>Target frequency band</summary><div class="fields">
      ${field('Band from · Hz (empty: whole sweep)', 'pi-band-low')}${field('Band to · Hz', 'pi-band-high')}</div>
    </details><p class="hint" id="pi-target-help"></p>
    <div class="files"><button id="pi-run" class="primary" type="button">Calculate PDN impedance</button><button id="pi-cancel" type="button" disabled>Cancel calculation</button></div>
    <details id="pi-geometry" class="analysis-advanced"><summary>Plane outline and material</summary>
    <div class="fields">
      <label class="wide">Outline · mm (x, y per line, or circle x y r)<textarea id="pi-outline" rows="4" spellcheck="false"></textarea></label>
      <label class="wide">Holes · mm (one per line: circle x y r [segments], rect x0 y0 x1 y1 or polygon x1 y1 …)<textarea id="pi-holes" rows="2" spellcheck="false"></textarea></label>
      ${field('Separation · µm', 'pi-separation')}
      <label>Dielectric<select id="pi-dielectric"><option value="wideband">Wideband (causal)</option><option value="constant">Constant tan δ</option><option value="kept">Saved model (kept as is)</option></select></label>
      ${field('εr', 'pi-eps')}${field('tan δ', 'pi-tand')}${field('At · GHz', 'pi-ref-ghz')}${field('Model from · Hz', 'pi-low')}${field('Model to · Hz', 'pi-high')}
      ${field('Copper conductivity · S/m (empty: lossless)', 'pi-sigma')}${field('Copper thickness · µm', 'pi-thickness')}
      <label>Copper model<select id="pi-surface"><option value="finite">Finite thickness</option><option value="skin">Skin depth</option></select></label></div>
    <div class="files"><button id="pi-mat-open" type="button">Open material…</button><button id="pi-mat-save" type="button">Save material…</button>
      <input id="pi-mat-file" type="file" accept=".json,application/json" hidden></div>
</details>
    <details class="analysis-advanced"><summary>Frequencies and method</summary>
    <div class="fields">
      <label>Grid<select id="pi-grid"><option value="log">Logarithmic</option><option value="kept">Saved list (kept as is)</option></select></label>
      ${field('Start · Hz', 'pi-start')}${field('Stop · Hz', 'pi-stop')}${field('Points', 'pi-points')}
      <label>Method<select id="pi-method"><option value="modal">Modal (default)</option><option value="cavity">Cavity (rectangle, no mesh)</option><option value="direct">Direct (checks modal)</option></select></label>
      ${field('Added frequencies at most', 'pi-max-added')}${field('Peak tolerance', 'pi-refine-tol')}
      <label>Resonance seeds<select id="pi-seeds"><option value="on">On</option><option value="off">Off</option><option value="absent">Not set (off)</option></select></label>
      <label>Refine dips<select id="pi-minima"><option value="on">On</option><option value="off">Off</option><option value="absent">Not set (off)</option></select></label></div>
    </details><details class="pi-advanced analysis-advanced"><summary>Mesh, output and budgets</summary><div class="fields">
      ${field('Port edge · mm (empty: default)', 'pi-edge')}${field('Largest edge · mm (empty: default)', 'pi-far')}${field('Grade', 'pi-grade')}
      ${field('Mode ratio', 'pi-mode-ratio')}${field('Cells per wavelength', 'pi-cells')}${field('Cavity lobes', 'pi-lobes')}
      <label>Result output<select id="pi-output"><option value="set">As chosen below</option><option value="absent">Not set (plane network, no details)</option></select></label>
      <label><span><input id="pi-plane-network" type="checkbox"> Plane network in the result</span></label>
      <label><span><input id="pi-details" type="checkbox"> Violation details</span></label>
      ${field('Node budget (≤ 50000)', 'pi-max-nodes')}${field('Mode budget (≤ 400)', 'pi-max-modes')}${field('Port budget (≤ 100)', 'pi-max-ports')}${field('Frequency budget (≤ 5000)', 'pi-max-frequencies')}
      ${field('Reference · Ω', 'pi-reference')}</div>
      <p class="hint">The engine refuses a run before meshing when ports² × the most frequencies it may hold (given, band ends and added) exceeds 12,500,000, or 500,000 with the plane network in the result.</p></details>
    <p class="hint" id="pi-cost"></p>
    <details class="analysis-advanced"><summary>Analysis files</summary><div class="files"><button id="pi-save" type="button">Save PDN analysis</button><button id="pi-open" type="button">Open PDN analysis or result…</button><button id="pi-export" type="button" disabled>Export result</button>
      <input id="pi-file" type="file" accept=".json,application/json" hidden></div></details>
    </section></div>
    <details class="analysis-extra" id="pi-ports-editor"><summary>Ports</summary>
    <p class="hint">A port is a patch where a device, capacitor or regulator connects between the planes: a load (its impedance is the result), a decoupling capacitor (C, ESR, ESL and mounting inductance in series), a regulator (R and L to an ideal source) or open.</p>
    <div class="table-scroll"><table class="pi-ports"><thead><tr><th scope="col">Name</th><th scope="col">Role</th><th scope="col">Patch</th><th scope="col">x · mm</th><th scope="col">y · mm</th><th scope="col">Size · mm</th>
      <th scope="col">C · µF</th><th scope="col">ESR · mΩ</th><th scope="col">ESL · nH</th><th scope="col">Mounting L · nH</th><th scope="col">R · mΩ</th><th scope="col">L · nH</th><th scope="col"><span class="visually-hidden">Remove</span></th></tr></thead>
      <tbody id="pi-port-rows"></tbody></table></div>
    <div class="files"><button id="pi-add-port" type="button">Add port</button></div>
</details>
    <div id="pi-result" class="panel" hidden>
      <p class="stale-note" id="pi-stale" hidden>Out of date: the inputs changed after this calculation. Calculate again; it cannot be exported.</p>
      <p id="pi-summary"></p>
      <p id="pi-band-caption" hidden></p>
      <svg id="pi-plot" class="ch-plot" tabindex="-1" role="img" aria-label="Impedance seen by each load against the target"></svg>
      <div class="table-scroll"><table class="pi-checks"><thead><tr><th scope="col">Load</th><th scope="col">Largest |Z|</th><th scope="col">At</th><th scope="col">Margin</th><th scope="col">Target met</th></tr></thead><tbody id="pi-check-rows"></tbody></table></div>
      <div class="table-scroll"><table class="pi-violations"><caption>Bands above the target</caption><thead><tr><th scope="col">Load</th><th scope="col">From</th><th scope="col">To</th><th scope="col">Samples</th><th scope="col">Widest gap</th><th scope="col">Smallest |Z|</th><th scope="col">Dips</th></tr></thead><tbody id="pi-violation-rows"></tbody></table></div>
      <section id="pi-plane" aria-labelledby="pi-plane-heading" hidden>
        <h3 id="pi-plane-heading">Bare plane network</h3>
        <p id="pi-plane-summary"></p>
        <svg id="pi-plane-plot" class="ch-plot" role="img" aria-label="Impedance of each port on the bare planes"></svg>
        <div class="files"><button id="pi-touchstone" type="button">Download Touchstone</button></div>
        <p class="hint">The plane pair alone, between its ports: no capacitor, regulator or load connected. The Touchstone file holds S at the reference impedance, written by the engine.</p>
      </section>
      <div id="pi-notes" class="eye-warnings"></div></div></section>`;
  const $ = id => root.querySelector('#' + id);
  const say = (text, tone = '') => { const s = $('pi-status'); s.textContent = text; s.hidden = !text; s.classList.toggle('error', tone === 'error'); s.classList.toggle('busy', tone === 'busy'); s.classList.toggle('success', tone === 'success'); };
  const IDS = {outline: 'pi-outline', holes: 'pi-holes', separation_um: 'pi-separation', dielectric: 'pi-dielectric', eps_r: 'pi-eps', tan_delta: 'pi-tand', reference_ghz: 'pi-ref-ghz',
    low_hz: 'pi-low', high_hz: 'pi-high', conductivity: 'pi-sigma', thickness_um: 'pi-thickness', surface: 'pi-surface',
    target: 'pi-target', voltage: 'pi-voltage', ripple_pct: 'pi-ripple', step_a: 'pi-step', target_mohm: 'pi-target-mohm', band_low: 'pi-band-low', band_high: 'pi-band-high',
    grid: 'pi-grid', start_hz: 'pi-start', stop_hz: 'pi-stop', points: 'pi-points', method: 'pi-method', max_added: 'pi-max-added', refine_tol: 'pi-refine-tol',
    seeds: 'pi-seeds', minima: 'pi-minima', edge_mm: 'pi-edge', far_mm: 'pi-far', grade: 'pi-grade', mode_ratio: 'pi-mode-ratio', cells: 'pi-cells', lobes: 'pi-lobes',
    output: 'pi-output', plane_network: 'pi-plane-network', details: 'pi-details',
    max_nodes: 'pi-max-nodes', max_modes: 'pi-max-modes', max_ports: 'pi-max-ports', max_frequencies: 'pi-max-frequencies', reference: 'pi-reference'};
  const PORT_FIELDS = ['x', 'y', 'size', 'c_uf', 'esr_mohm', 'esl_nh', 'mount_nh', 'r_mohm', 'l_nh'];
  const ROLE_FIELDS = {decap: ['c_uf', 'esr_mohm', 'esl_nh', 'mount_nh'], vrm: ['r_mohm', 'l_nh']};
  let state = defaultPowerState(), result = null, receiptText = '', plane = null, busy = false;

  function portRowElement(row, index) {
    const tr = document.createElement('tr'); tr.dataset.index = String(index);
    const cell = child => { const td = document.createElement('td'); td.append(child); return td; };
    const input = (key, label) => Object.assign(document.createElement('input'), {type: 'text', inputMode: key === 'name' ? 'text' : 'decimal', autocomplete: 'off', value: row[key] ?? '', className: 'pi-' + key,
      ariaLabel: `${label} of port ${index + 1}`});
    const select = (key, options, label) => { const s = document.createElement('select'); s.className = 'pi-' + key; s.ariaLabel = `${label} of port ${index + 1}`;
      s.replaceChildren(...options.map(([v, t]) => Object.assign(document.createElement('option'), {value: v, textContent: t}))); s.value = row[key]; return s; };
    const shapes = [['square', 'Square'], ['circle', 'Circle'], ...(row.shape === 'custom' ? [['custom', 'Saved shape']] : [])];
    tr.append(cell(input('name', 'Name')), cell(select('role', [['load', 'Load'], ['decap', 'Capacitor'], ['vrm', 'Regulator'], ['open', 'Open']], 'Role')), cell(select('shape', shapes, 'Patch')),
      ...PORT_FIELDS.map(k => cell(input(k, {x: 'x', y: 'y', size: 'Size', c_uf: 'C', esr_mohm: 'ESR', esl_nh: 'ESL', mount_nh: 'Mounting L', r_mohm: 'R', l_nh: 'L'}[k]))));
    const remove = Object.assign(document.createElement('button'), {type: 'button', className: 'pi-remove', textContent: 'Remove'}); remove.ariaLabel = `Remove port ${index + 1}`;
    tr.append(cell(remove));
    return tr;
  }
  function renderPorts() {
    $('pi-port-rows').replaceChildren(...state.ports.map(portRowElement));
    portToggles();
  }
  function portToggles() {
    for (const tr of $('pi-port-rows').children) {
      const row = state.ports[Number(tr.dataset.index)];
      for (const k of PORT_FIELDS) {
        const on = ['x', 'y', 'size'].includes(k) ? row.shape !== 'custom' : (ROLE_FIELDS[row.role] ?? []).includes(k);
        const el = tr.querySelector('.pi-' + k); el.disabled = busy || !on; el.closest('td').classList.toggle('field-off', !on);
      }
      for (const el of tr.querySelectorAll('select, .pi-name, .pi-remove')) el.disabled = busy;
    }
  }
  function readPorts() {
    for (const tr of $('pi-port-rows').children) {
      const row = state.ports[Number(tr.dataset.index)];
      for (const el of tr.querySelectorAll('input, select')) { const key = el.className.replace(/^pi-/, ''); row[key] = el.value; }
    }
  }
  function writeForm(s) {
    state = structuredClone(s);
    for (const [key, id] of Object.entries(IDS)) { const el = $(id); if (el.type === 'checkbox') el.checked = Boolean(state[key]); else el.value = state[key]; }
    $('pi-dielectric').querySelector('[value=kept]').hidden = state.dielectric !== 'kept';
    $('pi-grid').querySelector('[value=kept]').hidden = state.grid !== 'kept';
    renderPorts(); toggles(); help();
  }
  function readForm() {
    readPorts();
    for (const [key, id] of Object.entries(IDS)) { const el = $(id); state[key] = el.type === 'checkbox' ? el.checked : el.value; }
    return state;
  }
  function toggles() {
    const off = (ids, on) => ids.forEach(id => { $(id).closest('label').classList.toggle('field-off', !on); $(id).disabled = busy || !on; });
    const kind = $('pi-dielectric').value, target = $('pi-target').value, grid = $('pi-grid').value;
    off(['pi-eps', 'pi-tand'], kind !== 'kept'); off(['pi-ref-ghz', 'pi-low', 'pi-high'], kind === 'wideband');
    off(['pi-voltage', 'pi-ripple', 'pi-step'], target === 'ripple'); off(['pi-target-mohm'], target === 'impedance'); off(['pi-band-low', 'pi-band-high', 'pi-minima'], target !== 'none');
    off(['pi-start', 'pi-stop', 'pi-points'], grid === 'log');
    off(['pi-seeds'], $('pi-method').value !== 'direct'); off(['pi-lobes'], $('pi-method').value === 'cavity');
    off(['pi-plane-network', 'pi-details'], $('pi-output').value === 'set');
    portToggles();
  }
  // Target value and cost class beside the inputs (from the document the form would save).
  function help() {
    let doc = null;
    try { doc = pdnDocument(readForm()); } catch { /* shown on calculate */ }
    drawPlaneLayout($('pi-plan'), $('pi-legend'), state);
    const ohms = doc ? targetOhms(doc.target) : null;
    $('pi-target-help').textContent = ohms === null ? 'Without a target the result shows |Z| only.'
      : `Target ${formatOhms(ohms)}${doc.target.kind === 'ripple' ? ' = supply × ripple / current step' : ''}${doc.target.frequency_hz ? `, judged from ${formatFrequency(doc.target.frequency_hz[0])} to ${formatFrequency(doc.target.frequency_hz[1])}` : ', judged over the whole sweep'}.`;
    const c = doc ? pdnCost(doc) : null;
    $('pi-cost').textContent = !c?.work ? ''
      : `${c.wavelengths.toPrecision(2)} wavelengths across at the highest frequency; ${doc.ports.length} ports × up to ${c.work.most} frequencies = ${c.work.values.toLocaleString('en-US')} values`
        + (c.work.refused ? ' — above the engine’s limit; the engine will refuse it.' : '.') + (c.cost === 'heavy' ? ' Heavy: saved for a computer on phones and small devices.' : '');
  }
  function controls() {
    for (const id of ['pi-run', 'pi-save', 'pi-add-port', 'pi-mat-open', 'pi-mat-save']) $(id).disabled = busy;
    $('pi-open').disabled = busy; $('pi-cancel').disabled = !busy;
    $('pi-export').disabled = busy || !receiptText || $('pi-result').classList.contains('stale');
    $('pi-touchstone').disabled = busy || !plane || $('pi-result').classList.contains('stale');
    for (const el of root.querySelectorAll('.fields input, .fields select, .fields textarea')) el.disabled = busy;
    if (!busy) toggles(); else portToggles();
  }
  function clearBands() {
    $('pi-bands').hidden = true;
    $('pi-band-buttons').replaceChildren();
    $('pi-band-caption').hidden = true;
    $('pi-plot').removeAttribute('aria-describedby');
    if (result && $('pi-plot').querySelector('.pi-band-point, .pi-band-range')) {
      drawImpedance(result);
    }
  }
  function stale() {
    if (!result) return;
    if (!$('pi-bands').hidden) {
      clearBands();
      say('Inputs changed. Calculate again to check the target.');
    }
    $('pi-result').classList.add('stale'); $('pi-stale').hidden = false; $('pi-export').disabled = true; $('pi-touchstone').disabled = true;
  }
  async function task(label, work) {
    if (busy) return;
    // Disabling the focused control would drop keyboard focus to the page: it moves to Cancel while
    // the task runs and returns afterwards, unless the user has moved it elsewhere.
    const from = root.contains(document.activeElement) ? document.activeElement : null;
    busy = true; controls(); say(label, 'busy');
    if (from) $('pi-cancel').focus({preventScroll: true});
    try { await work(); }
    catch (error) { say(error.name === 'AbortError' ? 'Calculation cancelled. No result retained.' : error.message, 'error'); }
    finally { busy = false; controls();
      const now = document.activeElement;
      if (from?.isConnected && !from.disabled && (!now || now === document.body || now === $('pi-cancel'))) from.focus({preventScroll: true});
    }
  }
  const documentText = () => transport.run({action: 'pdn-document', document: pdnDocument(readForm())});
  // An engine text in its own words, then a guidance line in the interface language.
  function engineLines(texts) {
    return texts.flatMap(text => {
      const original = Object.assign(document.createElement('p'), {textContent: text}); original.setAttribute('data-i18n-skip', ''); original.lang = 'en';
      const kind = diagnosticKind(text);
      return kind ? [original, Object.assign(document.createElement('p'), {className: 'eye-guidance', textContent: DIAGNOSTIC_GUIDANCE[kind]})] : [original];
    });
  }
  function drawImpedance(r, band = null) {
    const t = r.target;
    logLogPlot($('pi-plot'), r.frequency_hz, loadMagnitudes(r), t ? {ohms: t.impedance_ohms, band: t.frequency_hz} : null, band);
  }
  function showBands(r, rows) {
    const heading = $('pi-bands-heading'), list = $('pi-band-buttons');
    $('pi-bands').hidden = !rows.length;
    if (!rows.length) return;
    const threshold = `Above the ${g(r.target.impedance_ohms * 1000)} mΩ target at the sampled frequencies`;
    heading.textContent = threshold;
    for (const band of rows) {
      const label = band.port + ' · ' + formatBand(band.low_hz, band.high_hz);
      const button = Object.assign(document.createElement('button'), {type: 'button'});
      button.setAttribute('aria-controls', 'pi-plot');
      button.setAttribute('aria-pressed', 'false');
      const value = Object.assign(document.createElement('strong'), {textContent: label});
      value.setAttribute('data-i18n-skip', '');
      button.append(value, Object.assign(document.createElement('span'), {textContent: 'View on graph'}));
      button.addEventListener('click', () => {
        for (const item of list.children) item.setAttribute('aria-pressed', String(item === button));
        drawImpedance(r, band);
        const caption = $('pi-band-caption'), plot = $('pi-plot');
        caption.replaceChildren(value.cloneNode(true), ' · ', Object.assign(document.createElement('span'), {textContent: threshold}));
        caption.hidden = false;
        plot.setAttribute('aria-describedby', 'pi-band-caption');
        plot.focus({preventScroll: true});
        plot.scrollIntoView({block: 'center', behavior: 'instant'});
      });
      list.append(button);
    }
  }
  function renderResult(r, trusted = true) {
    clearBands();
    result = r; $('pi-result').hidden = false; $('pi-result').classList.remove('stale'); $('pi-stale').hidden = true;
    const t = r.target, refinement = r.refinement ?? {};
    $('pi-summary').textContent = [`${r.method} method`, `${r.port_names.length} ports`, `${r.frequency_hz.length} frequencies`,
      refinement.added !== undefined ? `${refinement.added} added${refinement.complete === false ? ' (refinement stopped at its limit)' : ''}` : null,
      r.modes?.count !== undefined ? `${r.modes.count} modes` : null, r.mesh?.nodes !== undefined ? `${r.mesh.nodes} mesh nodes` : null,
      t ? (t.passed ? 'target met at every sample' : 'target not met') : 'no target'].filter(Boolean).join(' · ');
    drawImpedance(r);
    $('pi-check-rows').replaceChildren(...(t?.checks ?? []).map(c => {
      const tr = document.createElement('tr');
      for (const text of [c.port, formatOhms(c.maximum_ohms), formatFrequency(c.frequency_at_maximum_hz), formatOhms(c.margin_ohms), c.passed ? 'Yes' : 'No'])
        tr.append(Object.assign(document.createElement('td'), {textContent: text}));
      return tr;
    }));
    const rows = violationRows(t);
    if (trusted) showBands(r, rows);
    $('pi-violation-rows').replaceChildren(...(rows.length ? rows.map(v => {
      const tr = document.createElement('tr');
      for (const text of [v.port, formatFrequency(v.low_hz), formatFrequency(v.high_hz), v.samples ?? '—', v.widest_gap === null ? '—' : `${(v.widest_gap * 100).toPrecision(3)} %`,
        v.minimum_ohms === null ? '—' : formatOhms(v.minimum_ohms), v.dips ?? '—']) {
        const td = Object.assign(document.createElement('td'), {textContent: String(text)});
        if (text === v.dips && v.dips) td.setAttribute('data-i18n-skip', '');   // the engine's own label
        tr.append(td);
      }
      return tr;
    }) : [Object.assign(document.createElement('tr'), {innerHTML: '<td colspan="7">None at the samples.</td>'})]));
    // Engine notes and diagnostics in the engine's words.
    const d = r.diagnostics ?? {}, lines = [...(t?.notes ?? []), ...(d.warnings ?? [])];
    const values = [];
    if (d.passivity) values.push(`passivity: ${JSON.stringify(d.passivity)}`);
    if (d.dielectric_kk) values.push(`dielectric_kk: ${JSON.stringify(d.dielectric_kk)}`);
    if (d.skin_depth) values.push(`skin_depth: ${JSON.stringify(d.skin_depth)}`);
    for (const [name, p] of Object.entries(d.ports ?? {})) values.push(`port ${name}: ${JSON.stringify(p)}`);
    const raw = values.map(text => { const p = Object.assign(document.createElement('p'), {textContent: text, className: 'pi-diagnostic'}); p.setAttribute('data-i18n-skip', ''); p.lang = 'en'; return p; });
    $('pi-notes').replaceChildren(Object.assign(document.createElement('strong'), {textContent: 'Engine notes and diagnostics'}), ...engineLines(lines), ...raw);
    controls();
  }
  // The bare planes of the result (adapter plane files), shown when the result holds them.
  function showPlane(files) {
    plane = files ?? null; $('pi-plane').hidden = !plane;
    if (!plane) { $('pi-plane-plot').replaceChildren(); return; }
    const ref = [...new Set(plane.reference_ohms)].map(v => g(v)).join(', ');
    $('pi-plane-summary').textContent = `${plane.port_names.length} ports · ${plane.frequency_hz.length} frequencies · reference ${ref} Ω · ${planeFileName(plane)}`;
    logLogPlot($('pi-plane-plot'), plane.frequency_hz, planeMagnitudes(plane), null);
  }
  function load(doc, label) {
    writeForm(stateFromDocument(doc));
    say(`Opened ${label}.`, 'success');
  }

  $('pi-port-rows').addEventListener('input', () => { readPorts(); stale(); help(); });
  $('pi-port-rows').addEventListener('change', event => {
    readPorts();
    const tr = event.target.closest('tr'), row = state.ports[Number(tr.dataset.index)];
    if (event.target.classList.contains('pi-role')) {
      if (row.role === 'decap') Object.assign(row, {c_uf: row.c_uf || '1', esr_mohm: row.esr_mohm || '10', esl_nh: row.esl_nh || '0.5', mount_nh: row.mount_nh || '0.3'});
      if (row.role === 'vrm') Object.assign(row, {r_mohm: row.r_mohm || '2', l_nh: row.l_nh || '20'});
      renderPorts();
    }
    if (event.target.classList.contains('pi-shape') && row.shape !== 'custom') { delete row.raw; renderPorts(); }
    stale(); help(); portToggles();
  });
  $('pi-port-rows').addEventListener('click', event => {
    if (!event.target.classList.contains('pi-remove')) return;
    readPorts(); state.ports.splice(Number(event.target.closest('tr').dataset.index), 1); renderPorts(); stale(); help();
  });
  $('pi-legend').addEventListener('click', event => {
    const button = event.target.closest('button[data-port]');
    if (!button) return;
    $('pi-ports-editor').open = true;
    $('pi-port-rows').children[Number(button.dataset.port)]?.querySelector('.pi-name')?.focus();
  });
  $('pi-add-port').addEventListener('click', () => {
    readPorts(); state.ports.push({name: `c${state.ports.length + 1}`, shape: 'square', x: '30', y: '30', size: '2', role: 'decap', c_uf: '0.1', esr_mohm: '20', esl_nh: '0.4', mount_nh: '0.3'});
    renderPorts(); stale(); help();
  });
  for (const el of root.querySelectorAll('.fields input, .fields select, .fields textarea'))
    el.addEventListener(el.tagName === 'SELECT' || el.type === 'checkbox' ? 'change' : 'input', () => { readForm(); stale(); toggles(); help(); });
  $('pi-run').addEventListener('click', () => task('Calculating the plane-pair impedance in the engine…', async () => {
    clearBands();
    const built = await documentText();
    const reply = await transport.run({action: 'pdn-run', text: built.document_text});
    const execution = reply.receipt.execution;
    if (execution.status !== 'complete') {
      result = null; receiptText = ''; showPlane(null); $('pi-result').hidden = true;
      throw new Error(execution.error?.message ?? 'The PDN analysis did not complete.');
    }
    receiptText = reply.receipt_text; showPlane(reply.plane); renderResult(execution.result);
    const t = execution.result.target;
    say(!t ? 'Calculated.' : t.passed ? 'Calculated: the target is met at every sample.' : '', 'success');
  }));
  $('pi-cancel').addEventListener('click', () => { cancel?.(); });
  $('pi-save').addEventListener('click', () => task('Preparing the PDN analysis file…', async () => {
    const built = await documentText();
    download('sipi-pdn.json', built.document_text + '\n');
    const c = built.controls, flags = [c.max_input_bytes > 262144 ? `--max-input-bytes ${c.max_input_bytes}` : '', c.max_evaluations > 128 ? `--max-evaluations ${c.max_evaluations}` : ''].filter(Boolean).join(' ');
    say(`Saved sipi-pdn.json. Run it with “sipi run FILE ${flags ? flags + ' ' : ''}--output result.json”.`, 'success');
  }));
  $('pi-export').addEventListener('click', () => { if (receiptText && !$('pi-result').classList.contains('stale')) download('sipi-pdn-result.json', receiptText); });
  $('pi-touchstone').addEventListener('click', () => {
    if (!plane || $('pi-result').classList.contains('stale')) return;
    download(planeFileName(plane), plane.touchstone);
    say(`Saved ${planeFileName(plane)}.`, 'success');
  });
  $('pi-mat-save').addEventListener('click', () => task('Preparing the material file…', async () => {
    const reply = await transport.run({action: 'material-document', document: dielectricDocument(readForm())});
    download('plane-pair.sipi-dielectric.json', reply.document_text);
    say('Saved plane-pair.sipi-dielectric.json.', 'success');
  }));
  $('pi-mat-open').addEventListener('click', () => $('pi-mat-file').click());
  $('pi-mat-file').addEventListener('change', () => {
    const file = $('pi-mat-file').files[0]; $('pi-mat-file').value = ''; if (!file) return;
    task(`Reading ${file.name}…`, async () => {
      if (file.size > 200 * 1024) throw new Error('Material files must be at most 200 KiB.');
      const reply = await transport.run({action: 'material-open', text: await file.text()});
      writeForm(withMaterial(readForm(), reply.document)); stale();
      say(`Opened ${file.name} as the plane-pair dielectric.`, 'success');
    });
  });
  $('pi-open').addEventListener('click', () => $('pi-file').click());
  $('pi-file').addEventListener('change', () => {
    const file = $('pi-file').files[0]; $('pi-file').value = ''; if (!file) return;
    task(`Reading ${file.name}…`, async () => {
      if (file.size > 12 * 1024 * 1024) throw new Error('PDN files must be at most 12 MiB.');
      const text = await file.text();
      const reply = await transport.run({action: 'pdn-open', text});
      clearBands();
      load(reply.document, file.name);
      if (reply.kind === 'receipt') {
        if (reply.status !== 'complete') throw new Error(reply.error?.message ?? 'The receipt records a failed PDN analysis.');
        receiptText = reply.consistent ? text : '';
        showPlane(reply.consistent ? reply.plane : null);
        renderResult(reply.result, reply.consistent);
        say(reply.consistent ? `Opened ${file.name}: a result checked against its own input, not run again.`
          : 'Warning: the receipt does not match its own input or identity; do not rely on it.', reply.consistent ? 'success' : 'error');
      } else {
        result = null; receiptText = ''; showPlane(null); $('pi-result').hidden = true;
        say(`Opened ${file.name}. Calculate to run it.`, 'success');
      }
    });
  });
  writeForm(defaultPowerState()); controls();
  return {state: () => readForm()};
}
