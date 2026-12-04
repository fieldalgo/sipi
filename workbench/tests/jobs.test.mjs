import test from 'node:test';
import assert from 'node:assert/strict';
import {costClass, constrainedDevice, handoffRequest, EngineSession, HandoffRequired} from '../ui/jobs.js';

test('cost classes: searches, studies and saved design/study/yield inputs are heavy', () => {
  for (const action of ['analyze', 'document', 'network', 'template-document', 'template-open', 'design-document'])
    assert.equal(costClass({action}), 'light', action);
  assert.equal(costClass({action: 'design'}), 'heavy');
  assert.equal(costClass({action: 'study'}), 'heavy');
  for (const schema of ['sipi.impedance-design/4', 'sipi.impedance-study/1', 'sipi.line-quantity-yield/1', 'sipi.pair-impedance-design/2'])
    assert.equal(costClass({action: 'saved-analyze', text: JSON.stringify({schema})}), 'heavy', schema);
  for (const schema of ['sipi.transmission-line/8', 'sipi.template-section/1', 'sipi.quasistatic-line/1'])
    assert.equal(costClass({action: 'saved-analyze', text: JSON.stringify({schema})}), 'light', schema);
  assert.equal(costClass({action: 'saved-analyze', text: '{not json'}), 'light', 'the engine reports invalid text');
  assert.equal(costClass(null), 'light');
});

test('constrained devices: phones, small touch screens and low reported memory', () => {
  assert.equal(constrainedDevice({mobile: true}), true);
  assert.equal(constrainedDevice({maxTouchPoints: 5, width: 390}), true);
  assert.equal(constrainedDevice({maxTouchPoints: 5, width: 1366}), false, 'touch laptop');
  assert.equal(constrainedDevice({deviceMemory: 4, width: 1920}), true);
  assert.equal(constrainedDevice({deviceMemory: 8, width: 1920}), false);
  assert.equal(constrainedDevice({}), false, 'unknown memory alone is not constrained');
});

test('handoff requests save the search or study document', () => {
  const input = {action: 'design', template: 'coupled_microstrip', parameters: {width: 1}, design: {target: 100}};
  assert.deepEqual(handoffRequest(input), {...input, action: 'design-document'});
  assert.equal(handoffRequest({action: 'study'}).action, 'study-document');
  assert.equal(handoffRequest({action: 'saved-analyze', text: '{}'}), null);
});

function fakeTransport(reply) {
  const calls = [];
  return {calls, async run(input, options) { calls.push([input, options]); return reply(input, options); },
    async cancel() { calls.push(['cancel']); }, async close() {}};
}

test('a constrained session refuses heavy work before the engine and records the hand-off', async () => {
  const states = [];
  const transport = fakeTransport(() => assert.fail('no engine call'));
  const session = new EngineSession(transport, {runtime: 'browser', constrained: true, onState: s => states.push(s)});
  const input = {action: 'design', template: 'coupled_microstrip', parameters: {}, design: {}};
  await assert.rejects(session.run(input), error => error instanceof HandoffRequired && error.input === input);
  assert.equal(transport.calls.length, 0);
  assert.equal(session.state.handoff, input);
  assert.equal(states.at(-1).phase, 'idle');
});

test('the hand-off document is built through the engine without the gate', async () => {
  const transport = fakeTransport(input => ({document_text: JSON.stringify({schema: 'sipi.impedance-design/4', from: input.action})}));
  const session = new EngineSession(transport, {runtime: 'browser', constrained: true});
  const file = await session.handoffDocument({action: 'design', template: 't', parameters: {}, design: {}});
  assert.equal(file.name, 'sipi-width-search.json');
  assert.equal(JSON.parse(file.text).from, 'design-document');
  const saved = await session.handoffDocument({action: 'saved-analyze', text: '{"schema":"sipi.impedance-study/1"}'});
  assert.deepEqual(saved, {name: 'sipi-saved-input.json', text: '{"schema":"sipi.impedance-study/1"}'});
});

test('an unconstrained session runs heavy work, passes progress and keeps the identity from results', async () => {
  const states = [];
  const transport = fakeTransport((input, options) => {
    options.onProgress({id: 1, type: 'progress', stage: 'verify', loaded: 5, total: 10});
    options.onProgress({id: 1, type: 'progress', stage: 'calculating'});
    return {engine: {sipi: '1.2.3'}, runtime: {engine_commit: 'abcdef0123', pyodide: '0.29.5', manifest_sha256: 'f'.repeat(64), wasm_heap_bytes: 9}};
  });
  const session = new EngineSession(transport, {runtime: 'browser', onState: s => states.push({...s})});
  await session.run({action: 'design'});
  assert.deepEqual(states.map(s => s.phase), ['loading', 'loading', 'calculating', 'calculating', 'idle']);
  assert.equal(states[1].stage, 'verify'); assert.equal(states[1].loaded, 5);
  assert.deepEqual(session.state.identity, {sipi: '1.2.3', build: null, engine_commit: 'abcdef0123', pyodide: '0.29.5', manifest_sha256: 'f'.repeat(64), wasm_heap_bytes: 9});
  assert.equal(session.state.last.ok, true);
});

for (const runtime of ['local', 'browser']) {
  test(runtime + ' keeps the observed mesh peak through the solve and resets it for a new job', async () => {
    const states = [];
    const transport = fakeTransport((input, options) => {
      options.onProgress({stage: 'meshing', points: 300010, iteration: 12, evaluation: 'refinement'});
      options.onProgress({stage: 'field-solve', points: 299990, evaluation: 'refinement'});
      return {};
    });
    const session = new EngineSession(transport, {runtime, onState: state => states.push(state)});
    await session.run({action: 'design'});
    assert.equal(states[1].phase, 'calculating');
    assert.equal(states[2].peakPoints, 300010);
    assert.equal(states[2].mesh.points, 299990);
    assert.equal(states[3].phase, 'idle');
    await session.run({action: 'analyze'});
    assert.equal(states[4].peakPoints, 0);
    assert.equal(states[4].mesh, null);
  });
}

test('cancellation forgets the browser engine identity and records a cancelled run', async () => {
  const transport = fakeTransport(() => { throw new DOMException('Calculation cancelled.', 'AbortError'); });
  const session = new EngineSession(transport, {runtime: 'browser'});
  session.state.identity = {engine_commit: 'x'};
  await assert.rejects(session.run({action: 'analyze'}), {name: 'AbortError'});
  assert.equal(session.state.identity, null);
  assert.equal(session.state.last.cancelled, true);
});

test('the session reports the wrapped engine lifecycle for status messages', () => {
  const released = {reason: 'heap', heap_bytes: 1, calculation_ms: 2};
  assert.equal(new EngineSession({engineLoaded: false, released}).engineLoaded, false);
  assert.equal(new EngineSession({engineLoaded: false, released}).released, released);
  assert.equal(new EngineSession({}).engineLoaded, true, 'the local host has no engine to load');
  assert.equal(new EngineSession({}).released, null);
});

test('eye analyses are heavy when large or field-solving; heavy ones are saved as sipi-eye.json', async () => {
  const eye = (pattern, spu = 16, stat = {voltage_bins: 256, isi_oversample: 16}, kind = 'touchstone') =>
    JSON.stringify({schema: 'sipi.eye/1', network: {kind}, signal: {samples_per_ui: spu, pattern}, analysis: {statistical_eye: stat}});
  assert.equal(costClass({action: 'eye-run', text: eye({kind: 'prbs', order: 7, bits: null})}), 'light', 'PRBS7 at 16 samples/UI runs on a phone');
  assert.equal(costClass({action: 'eye-run', text: eye({kind: 'prbs', order: 15, bits: null})}), 'heavy', '32767 bits x 16 samples');
  assert.equal(costClass({action: 'eye-run', text: eye({kind: 'bits', bits: '0110'}, 64, {voltage_bins: 1024, isi_oversample: 64})}), 'heavy', 'statistical grid');
  assert.equal(costClass({action: 'eye-run', text: eye({kind: 'prbs', order: 7, bits: null}, 16, null, 'transmission-line')}), 'heavy', 'field solves');
  assert.equal(costClass({action: 'saved-analyze', text: eye({kind: 'prbs', order: 15, bits: null})}), 'heavy');
  for (const action of ['eye-document', 'eye-open', 'comparison-run', 'network-group-delay']) assert.equal(costClass({action}), 'light', action);
  const heavy = eye({kind: 'prbs', order: 15, bits: null});
  const session = new EngineSession({run: async () => assert.fail('a refused request must not reach the engine')}, {runtime: 'browser', constrained: true});
  await assert.rejects(session.run({action: 'eye-run', text: heavy}), HandoffRequired);
  assert.deepEqual(await session.handoffDocument({action: 'eye-run', text: heavy}), {name: 'sipi-eye.json', text: heavy});
});

test('a TDR is heavy only when large or field-solving; heavy ones are saved as sipi-tdr.json', async () => {
  const tdr = (dt, kind = 'touchstone') => JSON.stringify({schema: 'sipi.tdr/1', network: {kind}, time_domain: {dt_s: dt, duration_s: 20e-9, pre_time_s: 0}});
  assert.equal(costClass({action: 'tdr-run', text: tdr(3e-12)}), 'light');
  assert.equal(costClass({action: 'tdr-run', text: tdr(0.1e-12)}), 'heavy');
  assert.equal(costClass({action: 'tdr-run', text: tdr(3e-12, 'transmission-line')}), 'heavy');
  const session = new EngineSession({run: async () => assert.fail('a refused request must not reach the engine')}, {runtime: 'browser', constrained: true});
  await assert.rejects(session.run({action: 'tdr-run', text: tdr(0.1e-12)}), HandoffRequired);
  assert.equal((await session.handoffDocument({action: 'tdr-run', text: tdr(0.1e-12)})).name, 'sipi-tdr.json');
});
