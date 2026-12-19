import test from 'node:test';
import assert from 'node:assert/strict';
import {COST_TABLE} from '../ui/cost-table.js';
import {MODEL, tierOf, tableRow, modelFor, estimate, requestEstimate, formatSeconds, MEASURED_FREQUENCIES} from '../ui/cost.js';
import {costClass, handoffRequest, EngineSession, HandoffRequired} from '../ui/jobs.js';
import {refinementAdvice, adviceText, searchTolerances} from '../ui/search-advice.js';
import {translate} from '../ui/i18n.js';
import {TEMPLATE_STARTERS, starter} from '../ui/catalog.js';

const close = (a, b, tol = 1e-9) => assert.ok(Math.abs(a - b) <= tol * Math.max(1, Math.abs(b)), `${a} vs ${b}`);

test('the embedded table keeps the measured tiers, ratios and row keys', () => {
  assert.equal(COST_TABLE.schema, 'sipi.web-cost-table/1');
  assert.deepEqual(COST_TABLE.tiers, {fast: 2, moderate: 15});
  assert.deepEqual(COST_TABLE.ratio, {median: 1.81, max: 4.21});
  for (const [key, row] of Object.entries(COST_TABLE.rows)) {
    const [, operation] = key.split('|');
    assert.ok(['analyze', 'lossy', 'search'].includes(operation), key);
    assert.ok(['f', 'm', 'h'].includes(row[0]), key);
    assert.equal(row.length, 6, key);
  }
});

test('tiers: fast below 2 s, moderate below 15 s, heavy otherwise', () => {
  assert.equal(tierOf(1.99), 'fast');
  assert.equal(tierOf(2), 'moderate');
  assert.equal(tierOf(14.9), 'moderate');
  assert.equal(tierOf(15), 'heavy');
});

test('table rows are read by (template, operation)', () => {
  const row = tableRow('microstrip', 'analyze');
  assert.equal(row.tier, 'fast');
  assert.equal(row.status, 'complete');
  assert.ok(row.points > 0 && row.edge_size > 0);
  assert.equal(tableRow('microstrip', 'no-such-operation'), null);
  assert.equal(tableRow('no_such_template', 'analyze'), null);
  const e = estimate({template: 'microstrip', operation: 'analyze'});
  assert.equal(e.source, 'table');
  assert.equal(e.estimated, false);
  assert.equal(e.seconds, row.seconds);
  // No search row ends in an error since the refined-mesh correction (2026-12-04). The cutout
  // template was measured again with its own catalog starting values (2026-12-19): its analysis
  // completes; its lossy line is refused by the surface-loss model, so it has no estimate.
  const cutout = estimate({template: 'cutout_reference_microstrip', operation: 'analyze'});
  assert.equal(cutout.failed, false, 'measured with its catalog starting values');
  assert.equal(cutout.tier, 'moderate');
  assert.equal(estimate({template: 'cutout_reference_microstrip', operation: 'lossy'}), null, 'a lossy run that failed has no estimate');
  assert.equal(estimate({template: 'coupled_layered_conformal_coated_unbacked_coplanar', operation: 'search'}).failed, false, 'measured again with the correction');
});

test('the mesh-point model: browser = 1.81 x native, heap = 145 MiB + per-point slope', () => {
  // 20,000 points, analyze: 1.64 s x 2 native, x 1.81 in the browser.
  const a = modelFor('analyze', 2e4);
  close(a.seconds, 1.81 * 1.64 * 2);
  close(a.upper, a.seconds * 4.21 / 1.81);
  close(a.heap_mib, 145 + 5.3 * 20);
  const l = modelFor('lossy', 1e4);
  close(l.seconds, 1.81 * 3.86);
  close(l.heap_mib, 145 + 9.3 * 10);
  // Under 1 s: the fixed cost of about 1 s is added.
  const s = modelFor('analyze', 1000);
  close(s.seconds, 1.81 * 0.164 + 1);
  // A width search: 8-12 evaluations plus a refinement of about 5 solves.
  close(modelFor('search', 1e4).seconds, 1.81 * 1.64 * MODEL.search_solves);
  assert.equal(MODEL.search_solves, 15);
});

test('an edited mesh edge is estimated from N x (default edge / new edge) and marked as an estimate', () => {
  const row = tableRow('microstrip', 'analyze');
  const e = estimate({template: 'microstrip', operation: 'analyze', mesh: {edge_size: row.edge_size / 4}});
  assert.equal(e.source, 'model');
  assert.equal(e.estimated, true);
  assert.equal(e.points, Math.round(row.points * 4));
  close(e.seconds, modelFor('analyze', e.points).seconds);
  // The default edge reads the measured row.
  assert.equal(estimate({template: 'microstrip', operation: 'analyze', mesh: {edge_size: row.edge_size}}).source, 'table');
});

test('a lossy line at another frequency count is scaled linearly and marked as an estimate', () => {
  const base = estimate({template: 'microstrip', operation: 'lossy'});
  assert.equal(estimate({template: 'microstrip', operation: 'lossy', frequencies: MEASURED_FREQUENCIES}).estimated, false);
  const e = estimate({template: 'microstrip', operation: 'lossy', frequencies: 44});
  close(e.seconds, base.seconds * 4);
  close(e.upper, base.upper * 4);
  assert.equal(e.estimated, true);
  assert.equal(e.tier, tierOf(e.seconds));
});

test('requests: analyze and catalog-analyze use the analyze row, a design the search row, a hint wins', () => {
  assert.equal(requestEstimate({action: 'analyze', template: 'microstrip'}).seconds, tableRow('microstrip', 'analyze').seconds);
  assert.equal(requestEstimate({action: 'catalog-analyze', template: 'microstrip'}).seconds, tableRow('microstrip', 'analyze').seconds);
  assert.equal(requestEstimate({action: 'design', template: 'microstrip'}).seconds, tableRow('microstrip', 'search').seconds);
  assert.equal(requestEstimate({action: 'saved-analyze', text: '{}', _cost: {template: 'microstrip', operation: 'lossy'}}).seconds,
    tableRow('microstrip', 'lossy').seconds);
  assert.equal(requestEstimate({action: 'saved-analyze', text: '{}'}), null);
  assert.equal(requestEstimate({action: 'analyze', template: 'no_such_template'}), null);
  assert.equal(requestEstimate(null), null);
});

test('cost classes follow the table: a heavy template analysis is heavy, a fast one stays light', () => {
  assert.equal(costClass({action: 'catalog-analyze', template: 'asymmetric_coupled_coated_grounded_coplanar'}), 'heavy');
  assert.equal(costClass({action: 'analyze', template: 'asymmetric_coupled_coated_grounded_coplanar'}), 'heavy');
  assert.equal(costClass({action: 'catalog-analyze', template: 'microstrip'}), 'light');
  assert.equal(costClass({action: 'saved-analyze', text: '{}', _cost: {template: 'asymmetric_coupled_coated_grounded_coplanar', operation: 'lossy'}}), 'heavy');
  // An edited, much finer mesh turns a fast template heavy.
  const edge = tableRow('microstrip', 'analyze').edge_size;
  assert.equal(costClass({action: 'catalog-analyze', template: 'microstrip', mesh: {edge_size: edge / 20}}), 'heavy');
});

test('hand-off: an analysis saves its template document and the cost hint is dropped', () => {
  const input = {action: 'catalog-analyze', template: 'microstrip', parameters: {}, _cost: {template: 'microstrip', operation: 'analyze'}};
  assert.deepEqual(handoffRequest(input), {action: 'catalog-document', template: 'microstrip', parameters: {}});
  assert.equal(handoffRequest({action: 'analyze', template: 'microstrip'}).action, 'template-document');
});

test('the session strips the cost hint, reports the expected time and refuses heavy work on a constrained device', async () => {
  const seen = [], states = [];
  const transport = {run: async request => { seen.push(request); return {ok: true}; }, cancel() {}, close() {}};
  const session = new EngineSession(transport, {runtime: 'local', onState: s => states.push(s)});
  await session.run({action: 'saved-analyze', text: '{}', _cost: {template: 'microstrip', operation: 'lossy'}});
  assert.deepEqual(seen[0], {action: 'saved-analyze', text: '{}'});
  // The local (desktop) runtime shows the native estimate for this computer.
  const local = states.find(s => s.phase === 'calculating').expected;
  close(local.seconds, tableRow('microstrip', 'lossy').seconds / COST_TABLE.ratio.median);
  assert.equal(local.upper, null); assert.equal(local.computer, true);

  const phone = new EngineSession(transport, {runtime: 'browser', constrained: true, onState: s => states.push(s)});
  await assert.rejects(phone.run({action: 'catalog-analyze', template: 'asymmetric_coupled_coated_grounded_coplanar'}), HandoffRequired);
  assert.equal(phone.state.expected.tier, 'heavy');
  assert.equal(seen.length, 1, 'nothing reached the engine');
});

test('seconds are shown with one decimal below 10 s', () => {
  assert.equal(formatSeconds(0.84), '0.8');
  assert.equal(formatSeconds(9.96), '10.0');
  assert.equal(formatSeconds(22.4), '22');
});

test('refinement advice: shift between the meshes and the tolerance rule of the request', () => {
  const history = [
    {parameter: 1e-4, impedance: 108, stage: 'search'},
    {parameter: 6e-4, impedance: 91, stage: 'search'},
    {parameter: 2.67e-4, impedance: 100.03, stage: 'search'},
    {parameter: 2.67e-4, impedance: 100.24, stage: 'refinement'},
  ];
  // A design saved before the half-tolerance rule names a search tolerance equal to its
  // tolerance: residual + shift as a reference only.
  const full = {template: 'coupled_microstrip', design: {target: 100, tolerance: 0.01, search_tolerance: 0.01}};
  const a = refinementAdvice(history, full);
  close(a.shift_ohm, 0.21); close(a.residual_ohm, 0.03); close(a.miss_ohm, 0.24);
  assert.equal(a.mode, 'reference');
  close(a.needed_ohm, 0.24);
  assert.equal(a.same_width, true);
  const text = adviceText(a);
  assert.match(text, /^Refinement shift 0\.210 Ω at 0\.2670 mm \(refined minus search mesh\); search residual 0\.030 Ω\. /);
  assert.match(text, /no tolerance guarantees the refined check; for reference, residual \+ shift ≈ 0\.24 Ω/);
  assert.match(text, /The tolerance setting is not changed here\.$/);
  // Without a named search tolerance every template searches to half the tolerance:
  // 2 |shift| guarantees the check at this shift.
  for (const template of ['asymmetric_coupled_microstrip', 'coupled_microstrip', 'stripline', 'layered_coplanar_stripline']) {
    const half = refinementAdvice(history, {template, design: {target: 100, tolerance: 0.1}});
    assert.equal(half.mode, 'half', template); close(half.search_tolerance_ohm, 0.05); close(half.needed_ohm, 0.42);
    assert.match(adviceText(half), /^Refinement shift 0\.210 Ω .* The search stops at half the tolerance, so a tolerance of at least 2 × shift ≈ 0\.42 Ω guarantees/);
    assert.deepEqual(searchTolerances({template, design: {tolerance: 0.2}}), {tolerance: 0.2, search_tolerance: 0.1, explicit: false});
  }
  const half = refinementAdvice(history, {template: 'coupled_microstrip', design: {target: 100, tolerance: 0.5}});
  close(half.tolerance_ohm, 0.5); close(half.search_tolerance_ohm, 0.25);
  // A named search tolerance is kept as it is.
  assert.deepEqual(searchTolerances({template: 'stripline', design: {tolerance: 0.5, search_tolerance: 0.5}}), {tolerance: 0.5, search_tolerance: 0.5, explicit: true});
  // An explicit search tolerance below the tolerance: search tolerance + |shift|.
  const fixed = refinementAdvice(history, {template: 'coupled_microstrip', design: {target: 100, tolerance: 0.1, search_tolerance: 0.02}});
  assert.equal(fixed.mode, 'fixed'); close(fixed.needed_ohm, 0.23);
  assert.match(adviceText(fixed), /With search tolerance 0\.020 Ω, .*≈ 0\.23 Ω guarantees/);
  // A negative shift uses its magnitude; the default tolerance is 0.1 Ω.
  const b = refinementAdvice([{parameter: 1, impedance: 50.02, stage: 'search'}, {parameter: 1, impedance: 49.8, stage: 'refinement'}], {design: {target: 50}});
  close(b.needed_ohm, 2 * 0.22); assert.equal(b.tolerance_ohm, 0.1); assert.equal(b.search_tolerance_ohm, 0.05); assert.equal(b.mode, 'half');
  assert.equal(adviceText(b, 'number').includes('at 1.000 ('), true);
  // Every variant reads in Korean as a whole.
  for (const advice of [a, half, fixed]) {
    const korean = translate(adviceText(advice));
    assert.ok(korean && /세분 차이/.test(korean) && !/[A-Za-z]{4,}/.test(korean.replace(/\d+\.\d+ mm/g, '')), korean);
  }
  // No refinement row, no search row, or no target: no advice.
  assert.equal(refinementAdvice(history.slice(0, 3), full), null);
  assert.equal(refinementAdvice([history[3]], full), null);
  assert.equal(refinementAdvice(history, {design: {}}), null);
  assert.equal(refinementAdvice(undefined, full), null);
});

test('refinement advice for the measured real-engine miss of the catalog coupled microstrip search', () => {
  // Native run of the page's earlier request (100 Ω, 0.1 Ω, 0.1-0.6 mm, searching to the full
  // tolerance as the adapter then did): the search found 0.3207 mm at 100.069 Ω and the
  // refined mesh gave 100.123 Ω (residual +0.069, drift +0.054). A design saved then carries
  // search tolerance = tolerance, written here explicitly.
  const history = [{parameter: 1e-4, impedance: 167.2, stage: 'search'}, {parameter: 6e-4, impedance: 69.5, stage: 'search'},
    {parameter: 3.207e-4, impedance: 100.069, stage: 'search'}, {parameter: 3.207e-4, impedance: 100.123, stage: 'refinement'}];
  const a = refinementAdvice(history, {template: 'coupled_microstrip', design: {target: 100, bounds: [1e-4, 6e-4], tolerance: 0.1, search_tolerance: 0.1}});
  close(a.residual_ohm, 0.069, 1e-9); close(a.shift_ohm, 0.054, 1e-9); close(a.miss_ohm, 0.123, 1e-9);
  assert.equal(a.mode, 'reference');
  assert.ok(a.needed_ohm > 0.1);
  assert.equal(adviceText(a), 'Refinement shift 0.054 Ω at 0.3207 mm (refined minus search mesh); search residual 0.069 Ω. The saved search tolerance of this design equals its tolerance, so no tolerance guarantees the refined check; for reference, residual + shift ≈ 0.12 Ω would have accepted this width. The shift can differ at another width. The tolerance setting is not changed here.');
});

test('catalog starting values: the cutout reference microstrip has its own plane and cutout values', () => {
  assert.deepEqual(TEMPLATE_STARTERS.cutout_reference_microstrip, {cutout_width: '0.6', plane_width: '1', plane_thickness: '0.018'});
  for (const [name, value] of Object.entries(TEMPLATE_STARTERS.cutout_reference_microstrip))
    assert.equal(starter({name, kind: 'length'}, 'cutout_reference_microstrip'), value, name);
  assert.notEqual(starter({name: 'plane_width', kind: 'length'}, 'microstrip'), '1', 'other templates keep the general starters');
});

test('a search that ran again on the coarser mesh says so in one line, in both languages', async () => {
  const {retryNote, RETRY_NOTE} = await import('../ui/search-advice.js');
  assert.equal(retryNote({mesh_retry: {first_stage: 'refinement'}}), RETRY_NOTE);
  assert.equal(retryNote({search_mesh: {}}), '');
  assert.equal(retryNote(null), '');
  assert.match(translate(`Value found. Use it to update the design, then calculate. ${RETRY_NOTE}`), /^값을 찾았습니다\..* 더 성긴 찾기 메시로 다시 실행했습니다\./);
});

test('the time limit: fifteen minutes for searches, studies and yield, live or saved, five otherwise', async () => {
  const {LIMIT_SECONDS, LONG_LIMIT_SECONDS, limitSeconds, limitMessage} = await import('../ui/browser-transport.js');
  assert.equal(LIMIT_SECONDS, 300); assert.equal(LONG_LIMIT_SECONDS, 900);
  for (const action of ['design', 'study']) assert.equal(limitSeconds({action, template: 'microstrip'}), 900, action);
  for (const schema of ['sipi.impedance-design/6', 'sipi.corner-impedance-design/2', 'sipi.impedance-study/3', 'sipi.yield/1'])
    for (const action of ['saved-analyze', 'saved-receipt', 'saved-record'])
      assert.equal(limitSeconds({action, text: JSON.stringify({schema})}), 900, `${action} ${schema}`);
  for (const request of [{action: 'analyze', template: 'microstrip'}, {action: 'catalog-analyze'}, {action: 'eye-run', text: '{}'},
    {action: 'saved-analyze', text: JSON.stringify({schema: 'sipi.template-section/2'})}, {action: 'saved-analyze', text: 'not json'},
    {action: 'saved-analyze', text: '5'}, {action: 'design-document'}, {type: 'hello'}, null])
    assert.equal(limitSeconds(request), 300, JSON.stringify(request));
  assert.equal(limitMessage(300), 'Calculation exceeded the five-minute limit.');
  assert.equal(limitMessage(900), 'Calculation exceeded the fifteen-minute limit.');
});

test('the limit note: upper time at the request limit, or a search that may run twice', async () => {
  const {RETRY_NOTE, nearLimit, limitNote, handoffLimitNote} = await import('../ui/cost.js');
  // The retry template's search (measured 281 s, up to 653 s) gets the note because it may
  // retry; with an explicit request mesh the adapter never retries, and 653 s is below the
  // fifteen-minute limit, so no note remains.
  const retry = requestEstimate({action: 'design', template: 'coupled_coated_unbacked_coplanar'});
  assert.equal(retry.retry, true); assert.equal(retry.limit_seconds, 900);
  assert.equal(limitNote(retry), ' · may reach the fifteen-minute limit' + RETRY_NOTE);
  assert.equal(handoffLimitNote(retry), ` It may reach the fifteen-minute limit${RETRY_NOTE}.`);
  const explicit = requestEstimate({action: 'design', template: 'coupled_coated_unbacked_coplanar', mesh: {edge_size: 5e-7}});
  assert.equal(explicit.retry, undefined);
  assert.equal(limitNote(explicit), '');
  assert.equal(requestEstimate({action: 'analyze', template: 'coupled_coated_unbacked_coplanar'}).retry, undefined);
  // Other rows: the note follows the upper browser time against the request's limit.
  const fast = requestEstimate({action: 'analyze', template: 'microstrip'});
  assert.equal(fast.limit_seconds, 300);
  assert.equal(nearLimit(fast), false); assert.equal(limitNote(fast), ''); assert.equal(handoffLimitNote(fast), '');
  assert.equal(limitNote(requestEstimate({action: 'design', template: 'coupled_microstrip'})), '');   // up to 290 s of 900
  assert.equal(limitNote(requestEstimate({action: 'design', template: 'grounded_coplanar'})), '');   // up to 260 s of 900
  const lossy = requestEstimate({action: 'saved-analyze', text: '{}', _cost: {template: 'coupled_layered_conformal_coated_grounded_coplanar', operation: 'lossy'}});
  assert.equal(lossy.limit_seconds, 300);
  assert.equal(limitNote(lossy), ' · may reach the five-minute limit');   // up to 338 s of 300
  assert.equal(nearLimit({seconds: 100, upper: 299.9}), false);
  assert.equal(nearLimit({seconds: 100, upper: 300}), true);
  assert.equal(nearLimit({seconds: 100, upper: 899.9, limit_seconds: 900}), false);
  assert.equal(nearLimit(null), false);
});

test('the limit note is translated with the status line and the hand-off sentence', async () => {
  const {RETRY_NOTE} = await import('../ui/cost.js');
  const status = `Calculating… 12 s · expected about 477 s, up to 1109 s · may reach the fifteen-minute limit${RETRY_NOTE}`;
  assert.equal(translate(status), '계산 중… 12초 · 예상 약 477초, 최대 1109초 · 15분 한도에 닿을 수 있음(첫 찾기가 메시 점 한도에서 멈추면 한 번 더 찾음)');
  assert.equal(translate('Calculating… 12 s · expected about 145 s, up to 338 s · may reach the five-minute limit'), '계산 중… 12초 · 예상 약 145초, 최대 338초 · 5분 한도에 닿을 수 있음');
  assert.match(translate('Loading the calculation engine: verifying files… 3 s · expected about 395 s, up to 920 s (estimate from the mesh size) · may reach the fifteen-minute limit'),
    /^계산 엔진을 불러오는 중: .*… 3초 · 예상 약 395초, 최대 920초\(메시 크기로 추정\) · 15분 한도에 닿을 수 있음$/);
  assert.equal(translate(`Expected in this browser: about 477 s, up to 1109 s. It may reach the fifteen-minute limit${RETRY_NOTE}.`),
    '이 브라우저에서 예상: 약 477초, 최대 1109초. 15분 계산 한도에 닿을 수 있습니다(첫 찾기가 메시 점 한도에서 멈추면 한 번 더 찾음).');
  assert.equal(translate('Expected in this browser: about 145 s, up to 338 s. It may reach the five-minute limit.'),
    '이 브라우저에서 예상: 약 145초, 최대 338초. 5분 계산 한도에 닿을 수 있습니다.');
});

test('the desktop shows the native estimate for this computer and compares it with the limit', async () => {
  const {computerEstimate, expectation, nearLimit} = await import('../ui/cost.js');
  const median = COST_TABLE.ratio.median;
  // Browser: expected and upper browser time, the note from the upper value.
  const lossyRequest = {action: 'saved-analyze', text: '{}', _cost: {template: 'coupled_layered_conformal_coated_grounded_coplanar', operation: 'lossy'}};
  const lossy = requestEstimate(lossyRequest), row = tableRow('coupled_layered_conformal_coated_grounded_coplanar', 'lossy');
  assert.equal(expectation(lossy), ` · expected about ${formatSeconds(row.seconds)} s, up to ${formatSeconds(row.upper)} s` + (row.upper >= 300 ? ' · may reach the five-minute limit' : ''));
  // Desktop: browser estimate / the median ratio, no upper value, the note from that time.
  const native = computerEstimate(lossy);
  close(native.seconds, row.seconds / median);
  assert.equal(native.upper, null); assert.equal(native.limit_seconds, 300); assert.equal(native.tier, lossy.tier);
  assert.equal(expectation(native), ` · expected on this computer about ${formatSeconds(row.seconds / median)} s` + (row.seconds / median >= 300 ? ' · may reach the five-minute limit' : ''));
  assert.equal(computerEstimate(null), null); assert.equal(expectation(null), '');
  // The limit compares the native time: at the limit and just below it.
  assert.equal(nearLimit({seconds: 300, upper: null, limit_seconds: 300}), true);
  assert.equal(nearLimit({seconds: 299.9, upper: null, limit_seconds: 300}), false);
  assert.equal(nearLimit({seconds: 899.9, upper: null, limit_seconds: 900}), false);
  // A mesh-edited estimate: the model's native time (seconds / median) against five minutes.
  const edge = tableRow('microstrip', 'analyze').edge_size;
  for (const k of [2, 40, 80]) {
    const browser = requestEstimate({action: 'catalog-analyze', template: 'microstrip', mesh: {edge_size: edge / k}}), desk = computerEstimate(browser);
    assert.equal(desk.estimated, true);
    assert.equal(expectation(desk), ` · expected on this computer about ${formatSeconds(browser.seconds / median)} s (estimate from the mesh size)` + (browser.seconds / median >= 300 ? ' · may reach the five-minute limit' : ''), String(k));
  }
  // A width search on an explicit mesh (fifteen minutes): about 1.5 times finer reaches the limit
  // in the browser by its upper value but not on the desktop; 4 times finer reaches it on both.
  const searchEdge = tableRow('microstrip', 'search').edge_size;
  const finer = k => requestEstimate({action: 'design', template: 'microstrip', mesh: {edge_size: searchEdge / k}});
  assert.ok(nearLimit(finer(1.5)) && !nearLimit(computerEstimate(finer(1.5))), JSON.stringify(finer(1.5)));
  assert.match(expectation(computerEstimate(finer(1.5))), /^ · expected on this computer about \d+ s \(estimate from the mesh size\)$/);
  assert.ok(nearLimit(computerEstimate(finer(4))));
  assert.match(expectation(computerEstimate(finer(4))), /^ · expected on this computer about \d+ s \(estimate from the mesh size\) · may reach the fifteen-minute limit$/);
  // The search that may run twice keeps its retry note on the desktop.
  const retry = computerEstimate(requestEstimate({action: 'design', template: 'coupled_coated_unbacked_coplanar'}));
  assert.equal(retry.retry, true); assert.equal(retry.limit_seconds, 900);
  assert.match(expectation(retry), /^ · expected on this computer about \d+ s · may reach the fifteen-minute limit \(the search runs again if its first try stops at the mesh point limit\)$/);
});

test('the session: desktop status from the native estimate, hand-off from the browser estimate', async () => {
  const transport = {run: async () => ({ok: true}), cancel() {}, close() {}};
  const request = {action: 'catalog-analyze', template: 'asymmetric_coupled_coated_grounded_coplanar'};
  const browserRow = requestEstimate(request);
  for (const runtime of ['browser', 'local']) {
    const states = [];
    await new EngineSession(transport, {runtime, onState: s => states.push(s)}).run(request);
    const e = states.find(s => s.phase === 'calculating' || s.phase === 'loading').expected;
    if (runtime === 'browser') assert.deepEqual(e, browserRow);
    else { close(e.seconds, browserRow.seconds / COST_TABLE.ratio.median); assert.equal(e.upper, null); assert.equal(e.computer, true); }
  }
  // A constrained device saves the input with the browser estimate ("Expected in this browser").
  const phone = new EngineSession(transport, {runtime: 'browser', constrained: true});
  await assert.rejects(phone.run(request), HandoffRequired);
  assert.deepEqual(phone.state.expected, browserRow);
});

test('the session: a search keeps its retry note in the browser only', async () => {
  // The browser Worker keeps the 300,000-point limit, so the fallback search may run twice;
  // the desktop application searches without the limit, once (user decision, 2026-12-15).
  const {RETRY_NOTE, limitNote} = await import('../ui/cost.js');
  const transport = {run: async () => ({ok: true}), cancel() {}, close() {}};
  const request = {action: 'design', template: 'coupled_coated_unbacked_coplanar'};
  const seen = {};
  for (const runtime of ['browser', 'local']) {
    const states = [];
    await new EngineSession(transport, {runtime, onState: s => states.push(s)}).run(request);
    seen[runtime] = states.find(s => s.phase === 'calculating' || s.phase === 'loading').expected;
  }
  assert.equal(seen.browser.retry, true);
  assert.equal(limitNote(seen.browser), ' · may reach the fifteen-minute limit' + RETRY_NOTE);
  assert.equal(seen.local.retry, false);
  assert.equal(limitNote(seen.local), '');
});

test('the desktop estimate is translated with the status line', () => {
  assert.equal(translate('Calculating… 12 s · expected on this computer about 80 s'), '계산 중… 12초 · 이 컴퓨터에서 예상 약 80초');
  assert.equal(translate('Calculating… 3 s · expected on this computer about 0.5 s (estimate from the mesh size)'), '계산 중… 3초 · 이 컴퓨터에서 예상 약 0.5초(메시 크기로 추정)');
  assert.equal(translate('Calculating… 12 s · expected on this computer about 412 s (estimate from the mesh size) · may reach the five-minute limit'),
    '계산 중… 12초 · 이 컴퓨터에서 예상 약 412초(메시 크기로 추정) · 5분 한도에 닿을 수 있음');
  assert.equal(translate('Calculating… 12 s · expected on this computer about 264 s · may reach the fifteen-minute limit (the search runs again if its first try stops at the mesh point limit)'),
    '계산 중… 12초 · 이 컴퓨터에서 예상 약 264초 · 15분 한도에 닿을 수 있음(첫 찾기가 메시 점 한도에서 멈추면 한 번 더 찾음)');
  // The browser form keeps its upper value.
  assert.equal(translate('Calculating… 12 s · expected about 145 s, up to 338 s'), '계산 중… 12초 · 예상 약 145초, 최대 338초');
});
