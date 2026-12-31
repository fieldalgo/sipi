// The IBIS-AMI panel (ami.js) and the transports' AMI entry points; no engine, no host.
// Pre-registered criteria L5, L7 and the page part of C6 (sipi-lab notes/ibis-ami-cli-local-2026-12-31).
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';

// L5: nothing in the page grants a run later. Any storage read or write fails during these tests.
for (const name of ['localStorage', 'sessionStorage']) {
  Object.defineProperty(globalThis, name, {configurable: true, get() { throw new Error(`${name} was read`); }});
}
const ami = await import('../ui/ami.js');
const {BrowserTransport, AMI_WEB_REASON} = await import('../ui/browser-transport.js');

const STATUS = {enabled: true, statement: 'AMI models run as native code with your user rights. A separate process isolates crashes; it is not a sandbox. Every run asks for your confirmation.',
  models: [{id: 'a1', ibs: '/kit/fixture.ibs', model: 'tx', model_type: 'Output', sides: {tx: {available: true, parameters: [
    {path: 'Model_Specific.mode', name: 'mode', type: 'String', format: 'List', choices: ['fir', 'adapt'], default: 'fir'},
    {path: 'Model_Specific.tap_0', name: 'tap_0', type: 'Tap', format: 'Range', choices: null, default: 1},
    {path: 'Model_Specific.n', name: 'n', type: 'Integer', format: 'Value', choices: null, default: 3},
    {path: 'Model_Specific.on', name: 'on', type: 'Boolean', format: 'Value', choices: null, default: false}]},
    rx: {available: false, reason: 'no Rx executable'}}}]};

test('the page source keeps nothing between visits', async () => {  // L5
  const source = await readFile(new URL('../ui/ami.js', import.meta.url), 'utf8');
  assert.ok(!/localStorage|sessionStorage|indexedDB|document\.cookie/.test(source));
  assert.ok(!/ibis_ami_run|_ami_child|run_ami_init/.test(source));  // B7 (c) as registered
});

test('the browser app offers no AMI run and says why', async () => {  // L7
  const transport = new BrowserTransport();
  assert.deepEqual(await transport.ami('/api/ami'), {enabled: false, reason: AMI_WEB_REASON});
  await assert.rejects(transport.ami('/api/ami/prepare', {}), {message: AMI_WEB_REASON});
  assert.equal(transport.worker, null);  // no engine was loaded for it
  assert.equal(ami.disabledReason(await transport.ami('/api/ami')), AMI_WEB_REASON);
  assert.equal(ami.disabledReason(undefined), ami.WEB_REASON);
  assert.equal(ami.disabledReason(STATUS), '');
});

test('the desktop transport sends only the AMI endpoints and starts a run with confirm', async t => {
  const {LocalTransport} = await import('../ui/transport.js');
  const calls = [];
  const original = globalThis.fetch;
  globalThis.fetch = async (path, init) => {
    calls.push([path, init.method, init.body]);
    const value = path === '/api/job' ? {status: 'complete', result: {schema: 'sipi.ibis-ami-eye/1'}} : {status: 'running'};
    return {ok: true, json: async () => value};
  };
  t.after(() => { globalThis.fetch = original; });
  globalThis.location = {hash: '#token=abc', pathname: '/'};
  globalThis.history = {replaceState() {}};
  Object.defineProperty(globalThis, 'sessionStorage', {configurable: true, value: {getItem: () => null, setItem() {}}});
  try {
    const transport = new LocalTransport();
    await assert.rejects(transport.ami('/api/job', {}), /Not an AMI request/);
    await assert.rejects(transport.ami('/api/ami/confirm', {nonce: 'n'}), /Not an AMI request/);
    const result = await transport.run({nonce: 'n'}, {path: '/api/ami/confirm'});
    assert.equal(result.schema, 'sipi.ibis-ami-eye/1');
    assert.deepEqual(calls[0].slice(0, 2), ['/api/ami/confirm', 'POST']);
    assert.equal(calls[0][2], JSON.stringify({nonce: 'n'}));
  } finally {
    Object.defineProperty(globalThis, 'sessionStorage', {configurable: true, get() { throw new Error('sessionStorage was read'); }});
  }
});

test('model menus, parameter values and the confirmation rows', () => {
  assert.deepEqual(ami.sideModels(STATUS, 'tx'), [{id: 'a1', label: 'tx (Output) · fixture.ibs'}]);
  assert.deepEqual(ami.sideModels(STATUS, 'rx'), []);
  const params = STATUS.models[0].sides.tx.parameters;
  assert.deepEqual(ami.selectionsFrom(params, {'Model_Specific.mode': 'adapt', 'Model_Specific.tap_0': '0.8',
    'Model_Specific.n': '4', 'Model_Specific.on': 'True'}),
  {'Model_Specific.mode': 'adapt', 'Model_Specific.tap_0': 0.8, 'Model_Specific.n': 4, 'Model_Specific.on': true});
  assert.deepEqual(ami.selectionsFrom(params, {'Model_Specific.mode': 'fir', 'Model_Specific.tap_0': ''}), {});
  const rows = ami.confirmationRows({chain: ['channel', 'tx.rise', 'tx AMI_Init'], corner: 'slow',
    sides: {tx: {model: 'tx', library_path: '/kit/lib.so', sha256: 'ab'.repeat(32), size: 1234, parameters_in: '(m (mode "fir"))'}}});
  assert.deepEqual(rows, [['Transmitter model', 'tx · /kit/lib.so'], ['Transmitter library SHA-256', `${'ab'.repeat(32)} (1234 B)`],
    ['Transmitter parameters in', '(m (mode "fir"))'], ['Corner', 'slow'], ['Order of stages', 'channel → tx.rise → tx AMI_Init']]);
});

test('an AMI result gives the eye view the same object as an eye run', () => {  // C6 (page)
  const eye = {model: 'nrz-terminated-pulse', grid: {}, diagnostics: {warnings: []}, pulse: {}, bit_eye: null, statistical_eye: null};
  const result = {schema: 'sipi.ibis-ami-eye/1', eye, ami: {chain: ['channel'], notes: ['n'], statement: 's',
    tx: {model: 'tx', library_path: '/kit/lib.so', library_sha256: 'cd', parameters_out: '(m)', message: 'ok'}}};
  assert.equal(ami.eyeOf(result), eye);
  assert.throws(() => ami.eyeOf({schema: 'sipi.execution-receipt/1'}), /did not return an AMI eye result/);
  assert.deepEqual(ami.resultRows(result).map(r => r[0]), ['Order of stages', 'Transmitter model', 'Transmitter library SHA-256',
    'Transmitter parameters out', 'Transmitter message']);
});
