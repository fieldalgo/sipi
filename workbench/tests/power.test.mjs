import test from 'node:test';
import assert from 'node:assert/strict';
import {PDN_SCHEMA, defaultPowerState, pdnDocument, stateFromDocument, parseShape, parseHoles, shapeText, logGrid, reconcile,
  workValues, pdnCost, targetOhms, violationRows, loadMagnitudes, planeMagnitudes, planeFileName, diagnosticKind, DIAGNOSTIC_GUIDANCE, formatOhms, formatFrequency, formatBand,
  MAX_WORK_VALUES, MAX_NETWORK_VALUES} from '../ui/power.js';
import {costClass, handoffRequest, EngineSession, HandoffRequired} from '../ui/jobs.js';
import {translate} from '../ui/i18n.js';

const json = value => JSON.stringify(value);

test('a new document follows the engine example with the recommended switches', () => {
  const doc = pdnDocument(defaultPowerState());
  assert.equal(doc.schema, PDN_SCHEMA);
  assert.deepEqual(doc.plane_pair.outline, {polygon: [[0, 0], [0.1, 0], [0.1, 0.08], [0, 0.08]]});
  assert.deepEqual(doc.plane_pair.holes, [{circle: {center: [0.075, 0.02], radius_m: 0.005, segments: 32}}]);
  assert.equal(doc.plane_pair.separation_m, 1e-4);
  assert.deepEqual(doc.plane_pair.dielectric, {schema: 'sipi.dielectric/1', kind: 'wideband',
    parameters: {eps_ref: 4.2, tan_delta_ref: 0.02, reference_hz: 1e9, low_hz: 1e3, high_hz: 1e12}});
  assert.deepEqual(doc.plane_pair.conductor, {conductivity_s_per_m: 5.8e7, thickness_m: 35e-6, surface_impedance: 'finite'});
  assert.deepEqual(doc.ports.map(p => [p.name, p.role]), [['ic', 'load'], ['c1', 'decap'], ['vrm', 'vrm']]);
  assert.deepEqual(doc.ports[1].model, {capacitance_f: 1e-6, esr_ohms: 0.01, esl_h: 0.5e-9, mounting_inductance_h: 0.3e-9});
  assert.deepEqual(doc.ports[2].model, {resistance_ohms: 0.002, inductance_h: 20e-9});
  assert.equal(doc.ports[0].model, null);
  assert.equal(doc.frequency_hz.length, 200);
  assert.equal(doc.frequency_hz[0], 1e4); assert.equal(doc.frequency_hz.at(-1), 1e9);
  assert.deepEqual(doc.target, {kind: 'ripple', voltage_v: 1, ripple: 0.05, current_step_a: 2, frequency_hz: [1e4, 1e8]});
  assert.ok(Math.abs(targetOhms(doc.target) - 0.025) < 1e-15);
  assert.equal(doc.solver.method, 'modal');
  assert.deepEqual(doc.solver.mesh, {edge_size_m: null, far_size_m: null, grade: 0.15});
  // Recommended for new documents (engine session): seeds, minima, details, no plane network.
  assert.deepEqual(doc.refinement, {max_added_frequencies: 1000, tolerance: 0.01, seed_resonances: true, minima: true});
  assert.deepEqual(doc.output, {plane_network: false, violation_details: true});
  assert.deepEqual(doc.budgets, {max_nodes: 30000, max_modes: 400, max_ports: 100, max_frequencies: 5000});
  assert.equal(doc.reference_ohms, 50);
});

test('removing the target disables dip refinement and preserves the preference for the next target', () => {
  const state = defaultPowerState();
  state.target = 'none';
  const doc = pdnDocument(state);
  assert.equal(doc.target, null);
  assert.equal(doc.refinement.minima, false);
  assert.deepEqual(pdnDocument(stateFromDocument(doc)), doc);
  state.target = 'impedance';
  assert.equal(pdnDocument(state).refinement.minima, true);
});

test('an opened document is written back unchanged, optional fields included or absent', () => {
  const doc = pdnDocument(defaultPowerState());
  assert.equal(json(pdnDocument(stateFromDocument(doc))), json(doc));
  // Without the optional fields (as before they existed): they stay absent.
  const old = structuredClone(doc); delete old.output; delete old.refinement.seed_resonances; delete old.refinement.minima;
  const s = stateFromDocument(old);
  assert.equal(s.seeds, 'absent'); assert.equal(s.minima, 'absent'); assert.equal(s.output, 'absent');
  assert.equal(json(pdnDocument(s)), json(old));
  // Values written by another program (not 12-digit decimals) are kept exactly.
  const py = structuredClone(doc);
  py.ports[1].shape.polygon = [[0.025, 0.019], [0.027000000000000003, 0.019], [0.027000000000000003, 0.021], [0.025, 0.021]];
  py.plane_pair.separation_m = 0.00010000000000000002; py.frequency_hz = [1e4, 3.3333333333333335e5, 1e7];
  py.target.frequency_hz = null; py.plane_pair.dielectric = {schema: 'sipi.dielectric/1', kind: 'debye', parameters: {eps_inf: 3.9, delta_eps: 0.4, relaxation_hz: 1e8}};
  const sp = stateFromDocument(py);
  assert.equal(sp.dielectric, 'kept'); assert.equal(sp.grid, 'kept'); assert.equal(sp.band_low, '');
  assert.equal(json(pdnDocument(sp)), json(py));
  // An edit changes only what was edited.
  sp.ports[0].x = '21';
  const edited = pdnDocument(sp);
  assert.notEqual(json(edited.ports[0]), json(py.ports[0]));
  assert.equal(json(edited.ports[1]), json(py.ports[1]));
});

test('saved port shapes: squares and circles are edited, other shapes are kept', () => {
  const doc = pdnDocument(defaultPowerState());
  doc.ports[0].shape = {circle: {center: [0.02, 0.02], radius_m: 0.001, segments: 16}};
  doc.ports[2].shape = {polygon: [[0.089, 0.069], [0.091, 0.069], [0.0905, 0.071]]};
  const s = stateFromDocument(doc);
  assert.deepEqual(s.ports.map(p => p.shape), ['circle', 'square', 'custom']);
  assert.equal(s.ports[0].size, '2');
  assert.equal(json(pdnDocument(s)), json(doc));
});

test('shape text: polygons, circles, rectangles; errors name the shape', () => {
  assert.deepEqual(parseShape('0, 0\n10, 0\n10, 5', 'outline'), {polygon: [[0, 0], [0.01, 0], [0.01, 0.005]]});
  assert.deepEqual(parseShape('circle 30 20 15', 'outline'), {circle: {center: [0.03, 0.02], radius_m: 0.015, segments: 32}});
  assert.deepEqual(parseShape('rect 1 2 3 4', 'hole 1'), {polygon: [[0.001, 0.002], [0.003, 0.002], [0.003, 0.004], [0.001, 0.004]]});
  assert.deepEqual(parseHoles('circle 1 1 0.5 16\npolygon 0 0 1 0 1 1'), [{circle: {center: [0.001, 0.001], radius_m: 0.0005, segments: 16}}, {polygon: [[0, 0], [0.001, 0], [0.001, 0.001]]}]);
  assert.deepEqual(parseHoles(''), []);
  assert.throws(() => parseShape('0, 0\n1, 1', 'outline'), /The outline needs at least three x, y points\./);
  assert.throws(() => parseShape('circle 1 2', 'hole 2'), /Write the hole 2 as “circle x y radius \[segments\]”\./);
  assert.throws(() => parseShape('0, a\n1, 1\n2, 2', 'outline'), /Enter a number for outline \(value 2\)\./);
  assert.equal(shapeText({circle: {center: [0.075, 0.02], radius_m: 0.005, segments: 32}}), 'circle 75 20 5 32');
  assert.equal(shapeText({polygon: [[0, 0], [0.1, 0], [0.1, 0.08]]}, {lines: false}), 'polygon 0 0 100 0 100 80');
});

test('the frequency grid and value reconciliation', () => {
  assert.deepEqual(logGrid(1e3, 1e6, 4).map(f => Number(f.toPrecision(12))), [1e3, 1e4, 1e5, 1e6]);
  assert.throws(() => logGrid(0, 1e6, 4), /Enter a start above 0 Hz/);
  assert.equal(reconcile(0.1, 0.1 + 1e-17), 0.1 + 1e-17, 'display rounding keeps the saved number');
  assert.equal(reconcile(0.11, 0.1), 0.11, 'an edit wins');
  assert.deepEqual(reconcile({a: [1, 2], b: 3}, {a: [1, 2, 3], b: 3 + 1e-15}), {a: [1, 2], b: 3 + 1e-15});
});

test('engine size limits before any mesh: ports² × the most frequencies', () => {
  const doc = pdnDocument(defaultPowerState());
  assert.deepEqual(workValues(doc), {most: 1201, values: 9 * 1201, refused: false, network: false});
  // 100 ports at 1,250 frequencies is the largest run (200 given + the 100 MHz band end + added).
  const big = {...doc, ports: Array.from({length: 100}, (_, k) => ({...doc.ports[0], name: 'p' + k})), refinement: {...doc.refinement, max_added_frequencies: 1049}};
  assert.equal(workValues(big).values, MAX_WORK_VALUES); assert.equal(workValues(big).refused, false);
  big.refinement.max_added_frequencies = 1050; assert.equal(workValues(big).refused, true);
  // With the plane network in the result the limit is 500,000.
  const net = {...doc, output: {plane_network: true, violation_details: true}, ports: Array.from({length: 20}, (_, k) => ({...doc.ports[0], name: 'p' + k}))};
  assert.equal(workValues(net).values, 20 * 20 * 1201); assert.ok(workValues(net).values <= MAX_NETWORK_VALUES); assert.equal(workValues(net).refused, false);
  net.ports.push({...doc.ports[0], name: 'p20'}); assert.equal(workValues(net).refused, true);
  delete net.output; assert.equal(workValues(net).network, true, 'absent output keeps the plane network');
});

test('cost class: anchored on the measured Pyodide runs', () => {
  const doc = pdnDocument(defaultPowerState());
  const light = pdnCost(doc);
  assert.equal(light.cost, 'light'); assert.ok(Math.abs(light.wavelengths - 0.684) < 1e-3);
  const s = defaultPowerState(); s.stop_hz = '3e9';
  const wide = pdnCost(pdnDocument(s));
  assert.equal(wide.cost, 'heavy'); assert.deepEqual(wide.reasons, ['size']);
  s.method = 'cavity'; s.holes = '';
  assert.equal(pdnCost(pdnDocument(s)).cost, 'light', 'the cavity method has no mesh');
  const direct = defaultPowerState(); direct.method = 'direct'; direct.seeds = 'off';
  assert.deepEqual(pdnCost(pdnDocument(direct)).reasons, ['direct']);
  direct.max_added = '0'; direct.points = '90';
  assert.equal(pdnCost(pdnDocument(direct)).cost, 'light');
  const fine = defaultPowerState(); fine.far_mm = '1';
  assert.deepEqual(pdnCost(pdnDocument(fine)).reasons, ['mesh']);
  const many = pdnDocument(defaultPowerState()); many.ports = Array.from({length: 30}, (_, k) => ({...many.ports[0], name: 'p' + k}));
  assert.ok(pdnCost(many).reasons.includes('ports'));
});

test('the shell session: a heavy PDN run is saved for a computer as sipi-pdn.json', async () => {
  const s = defaultPowerState(); s.stop_hz = '3e9';
  const heavy = JSON.stringify(pdnDocument(s)), light = JSON.stringify(pdnDocument(defaultPowerState()));
  assert.equal(costClass({action: 'pdn-run', text: light}), 'light');
  assert.equal(costClass({action: 'pdn-run', text: heavy}), 'heavy');
  assert.equal(handoffRequest({action: 'pdn-run', text: heavy}), null, 'the text is already the document');
  const session = new EngineSession({run: async () => ({}), cancel() {}, close() {}}, {runtime: 'browser', constrained: true});
  await assert.rejects(session.run({action: 'pdn-run', text: heavy}), HandoffRequired);
  assert.deepEqual(await session.handoffDocument({action: 'pdn-run', text: heavy}), {name: 'sipi-pdn.json', text: heavy});
});

test('result reading: load magnitudes, violation rows with the engine details', () => {
  const result = {load_ports: ['ic'], load_impedance_ohms: {real: [[[3]], [[0]]], imag: [[[4]], [[0.5]]]}};
  assert.deepEqual(loadMagnitudes(result), [{name: 'ic', values: [5, 0.5]}]);
  const target = {checks: [{port: 'ic', violations_hz: [[1e5, 2e6], [5e7, 8e7]],
    violation_details: [{frequency_hz: [1e5, 2e6], samples: 12, widest_gap: 0.06, minimum_ohms: 0.026, dips: 'refined'}, {frequency_hz: [5e7, 8e7], samples: 3, widest_gap: 0.2, minimum_ohms: 0.03, dips: 'unsearched'}]}]};
  assert.deepEqual(violationRows(target), [
    {port: 'ic', low_hz: 1e5, high_hz: 2e6, samples: 12, widest_gap: 0.06, minimum_ohms: 0.026, dips: 'refined'},
    {port: 'ic', low_hz: 5e7, high_hz: 8e7, samples: 3, widest_gap: 0.2, minimum_ohms: 0.03, dips: 'unsearched'}]);
  assert.deepEqual(violationRows({checks: [{port: 'ic', violations_hz: [[1, 2]]}]})[0].dips, null, 'without details');
  assert.deepEqual(violationRows(null), []);
  assert.equal(formatOhms(0.025), '25 mΩ'); assert.equal(formatOhms(1.5), '1.5 Ω');
  assert.equal(formatFrequency(1e5), '100 kHz'); assert.equal(formatFrequency(3.44896226e6), '3.449 MHz');
});

test('engine notes and diagnostics: kinds and guidance in both languages', () => {
  const samples = {
    passivity: 'the impedance is not passive: Re(Z) has an eigenvalue of -1e-6 times the largest |Z| entry at 1e+09 Hz',
    kk: "the dielectric model's eps' departs by 17.60% of eps' from the Kramers-Kronig value of its own loss across 1e+03-1e+09 Hz, so the model is not causal",
    skin: 'the skin depth exceeds the 3.5e-05 m copper thickness below 3.57e+06 Hz (12 of 200 samples): the sqrt(f) surface impedance understates',
    port: "port 'ic' is 0.12 of the shortest wavelength across (limit 0.1): its patch-averaged voltage is no longer that of one port",
    samples: 'Only the frequency samples are judged. Inside a violation band, a dip below the target that is narrower than the band\'s widest_gap and that no sample shows is not excluded, also when dips is "refined".',
  };
  for (const [kind, text] of Object.entries(samples)) {
    assert.equal(diagnosticKind(text), kind);
    const korean = translate(DIAGNOSTIC_GUIDANCE[kind]);
    assert.ok(korean && !/[A-Za-z]{5,}/.test(korean.replace(/Djordjevic–Sarkar/, '')), korean);
  }
  assert.equal(diagnosticKind('something else'), null);
});

test('Korean for composed power messages', () => {
  for (const [english, korean] of [
    ['Enter a number for port c1 ESL.', /포트 c1의 ESL에 숫자를 입력하세요/],
    ['Enter a number for outline (value 3).', /외곽\(값 3\)에 숫자를 입력하세요/],
    ['Enter a number for the separation.', /간격에 숫자를 입력하세요/],
    ['Target 25 mΩ, judged over the whole sweep.', /^목표 25 mΩ, 전체 주파수에서 판정\.$/],
    ['modal method · 3 ports · 282 frequencies · 82 added (refinement stopped at its limit) · 14 modes · 5822 mesh nodes · target met at every sample', /모드 합 방법 · 포트 3개 · 주파수 282개 · 82개 추가\(세분이 한도에서 멈춤\) · 모드 14개 · 메시 절점 5822개 · 모든 표본에서 목표 충족/],
    ['2.1 wavelengths across at the highest frequency; 3 ports × up to 1201 frequencies = 10,809 values.', /가로 2.1파장/],
    ['Mounting L of port 2', /^포트 2의 실장 L$/],
  ]) assert.match(translate(english) ?? '', korean, english);
});

test('violation range labels preserve single samples and distinguish close endpoints', () => {
  assert.equal(formatBand(1e5, 2e6), '100 kHz – 2 MHz');
  assert.equal(formatBand(1e5, 1e5), '100 kHz');
  assert.equal(formatBand(1e6, 1e6 + 5), '1 MHz – 1.000005 MHz');
});

test('the bare plane network: the own |Z| of each port and the Touchstone file name', () => {
  const plane = {port_names: ['ic', 'c1'], frequency_hz: [1e6, 1e7], reference_ohms: [50, 50], extension: 's2p', touchstone: '[Version] 2.0\n',
    z_ohms: {real: [[[3, 1], [1, 0]], [[0, 0], [0, 5]]], imag: [[[4, 9], [9, 2]], [[1, 0], [0, 12]]]}};
  assert.deepEqual(planeMagnitudes(plane), [{name: 'ic', values: [5, 1]}, {name: 'c1', values: [2, 13]}]);
  assert.equal(planeFileName(plane), 'sipi-plane-pair.s2p');
  assert.equal(translate('Bare plane network'), '맨 평면 네트워크');
  assert.equal(translate('3 ports · 25 frequencies · reference 50 Ω · sipi-plane-pair.s3p'), '포트 3개 · 주파수 25개 · 기준 50 Ω · sipi-plane-pair.s3p');
  assert.equal(translate('Saved sipi-plane-pair.s3p.'), 'sipi-plane-pair.s3p을(를) 저장했습니다.');
});
