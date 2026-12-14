// Expected browser time of a calculation, from the measured web cost table
// (tools/web_cost; ui/cost-table.js is generated from it) and, for an edited mesh, from
// the mesh-point model of the same measurement. Tiers: fast < 2 s runs at once; moderate
// < 15 s runs with its expected time shown; heavy shows its expected time and is saved
// for a computer on a constrained device. Measurements are a guide, not a guarantee.
import {COST_TABLE} from './cost-table.js';
import {LIMIT_SECONDS, limitSeconds} from './browser-transport.js';

const TIER = {f: 'fast', m: 'moderate', h: 'heavy'};
// Mesh-point model (native seconds per 10,000 points and WebAssembly heap per 1,000
// points, medians of the measurement); browser = native x the median Pyodide ratio.
export const MODEL = {per_1e4_s: {analyze: 1.64, lossy: 3.86}, heap_base_mib: 145, heap_per_1e3_mib: {analyze: 5.3, lossy: 9.3},
  search_solves: 15};     // a width search: 8-12 evaluations plus a refinement of about 5 solves
// Templates whose width search runs once more on a coarser mesh when the refined check of the
// first search stops at the mesh point limit, and only without an explicit request mesh
// (desktop/engine.py COARSER_ON_POINT_LIMIT, kept equal by tests/test_cost_table.py).
export const RETRY_SEARCH_TEMPLATES = new Set(['coupled_coated_unbacked_coplanar', 'coupled_layered_grounded_coplanar']);
export const tierOf = seconds => seconds < COST_TABLE.tiers.fast ? 'fast' : seconds < COST_TABLE.tiers.moderate ? 'moderate' : 'heavy';

export function tableRow(template, operation) {
  const row = COST_TABLE.rows[`${template}|${operation}`];
  return row ? {tier: TIER[row[0]], seconds: row[1], upper: row[2], points: row[3], status: row[4], edge_size: row[5]} : null;
}
// Browser seconds and heap for N mesh points (one solve of the given operation).
export function modelFor(operation, points) {
  const base = operation === 'lossy' ? 'lossy' : 'analyze';
  let native = MODEL.per_1e4_s[base] * points / 1e4;
  if (operation === 'search') native *= MODEL.search_solves;
  let seconds = COST_TABLE.ratio.median * native;
  if (seconds < 1) seconds += 1;         // the fixed cost of a short calculation in the browser
  return {seconds, upper: seconds * COST_TABLE.ratio.max / COST_TABLE.ratio.median,
    heap_mib: MODEL.heap_base_mib + MODEL.heap_per_1e3_mib[base] * points / 1e3};
}
// The estimate for one (template, operation) and an optional explicit mesh: the measured
// row, or, when the mesh edge differs from the measured default, the point model with
// N = N_table x (default edge / new edge), marked as an estimate.
export const MEASURED_FREQUENCIES = 11;   // the lossy-line rows were measured at 11 frequencies
export function estimate({template, operation, mesh, frequencies}) {
  const row = tableRow(template, operation);
  if (!row) return null;
  const e = estimateOf({template, operation, mesh, frequencies}, row);
  return operation === 'search' && RETRY_SEARCH_TEMPLATES.has(template) && !mesh ? {...e, retry: true} : e;
}
function estimateOf({template, operation, mesh, frequencies}, row) {
  // A lossy line at another frequency count: scaled linearly (an assumption, marked as such).
  if (operation === 'lossy' && Number.isInteger(frequencies) && frequencies !== MEASURED_FREQUENCIES) {
    const base = estimateOf({template, operation, mesh}, row), k = frequencies / MEASURED_FREQUENCIES;
    const seconds = base.seconds * k;
    return {...base, seconds, upper: base.upper * k, tier: tierOf(seconds), estimated: true, source: base.source + '+frequencies'};
  }
  const edge = mesh?.edge_size, base = row.edge_size;
  if (edge && base && Math.abs(edge - base) > 1e-12 * base && row.points) {
    const points = Math.round(row.points * base / edge), m = modelFor(operation, points);
    return {tier: tierOf(m.seconds), seconds: m.seconds, upper: m.upper, heap_mib: m.heap_mib, points, source: 'model', estimated: true};
  }
  return {tier: row.tier, seconds: row.seconds, upper: row.upper, heap_mib: row.points ? modelFor(operation, row.points).heap_mib : null,
    points: row.points, source: 'table', estimated: false, failed: row.status !== 'complete'};
}
// The estimate for an engine request; `_cost` ({template, operation}) is a hint the page
// adds to requests whose input does not name the template (the session removes it).
// It carries the time limit of the request (ui/browser-transport.js limitSeconds).
export function requestEstimate(input) {
  const e = requestRow(input);
  return e && {...e, limit_seconds: limitSeconds(input)};
}
function requestRow(input) {
  if (!input || typeof input !== 'object') return null;
  const hint = input._cost;
  if (hint?.template) return estimate({...hint, mesh: hint.mesh ?? input.mesh});
  if (['analyze', 'catalog-analyze'].includes(input.action) && input.template) return estimate({template: input.template, operation: 'analyze', mesh: input.mesh});
  if (input.action === 'design' && input.template) return estimate({template: input.template, operation: 'search', mesh: input.mesh});
  return null;
}
// The estimate for the computer running the desktop application, which calculates natively:
// the measured native one-core time, i.e. the browser estimate / the median Pyodide ratio
// (1.81). The table's upper value is the largest Pyodide ratio (4.21), which does not apply
// natively, and the measurement has no repeat runs or other computers to bound a native
// upper value, so none is given (upper: null). Tier, retry and the request's limit are kept.
export function computerEstimate(e) {
  return e ? {...e, seconds: e.seconds / COST_TABLE.ratio.median, upper: null, computer: true} : null;
}
// The limit note of an estimate: the upper browser time reaches the request's time limit
// (fifteen minutes for searches and studies, five otherwise), or the search may run twice.
// Composed into the status line and the hand-off sentence.
export const RETRY_NOTE = ' (the search runs again if its first try stops at the mesh point limit)';
const MINUTES = {300: 'five', 900: 'fifteen'};
const limitOf = e => e.limit_seconds ?? LIMIT_SECONDS;
// The browser estimate is compared by its upper value; an estimate for this computer has no
// upper value and is compared by its expected time.
export const nearLimit = e => Boolean(e) && ((e.upper ?? e.seconds) >= limitOf(e) || e.retry === true);
export const limitNote = e => nearLimit(e) ? ` · may reach the ${MINUTES[limitOf(e)]}-minute limit${e.retry ? RETRY_NOTE : ''}` : '';
export const handoffLimitNote = e => nearLimit(e) ? ` It may reach the ${MINUTES[limitOf(e)]}-minute limit${e.retry ? RETRY_NOTE : ''}.` : '';
export const formatSeconds = s => s < 10 ? s.toFixed(1) : String(Math.round(s));
// The status-line suffix of the running calculation: the browser time with its upper value,
// or in the desktop application the native time for this computer (computerEstimate), then
// the limit note.
export function expectation(e) {
  if (!e) return '';
  const range = e.computer ? `expected on this computer about ${formatSeconds(e.seconds)} s` : `expected about ${formatSeconds(e.seconds)} s, up to ${formatSeconds(e.upper)} s`;
  return ` · ${range}${e.estimated ? ' (estimate from the mesh size)' : ''}${limitNote(e)}`;
}
