import test from 'node:test';
import assert from 'node:assert/strict';
import {BrowserTransport, RELEASE_AFTER_MS, RELEASE_HEAP_BYTES} from '../ui/browser-transport.js';

// A scripted stand-in for the calculation Worker: each posted job is answered
// by the next queued reply, so the tests check only the page-side lifecycle.
function setup(t, replies) {
  const workers = [];
  class FakeWorker {
    constructor() { this.terminated = false; this.jobs = []; workers.push(this); }
    postMessage(job) {
      this.jobs.push(job);
      const reply = replies.shift();
      if (reply) queueMicrotask(() => this.onmessage?.({data: {id: job.id, ...reply}}));
    }
    terminate() { this.terminated = true; }
  }
  const original = Object.getOwnPropertyDescriptor(globalThis, 'Worker');
  Object.defineProperty(globalThis, 'Worker', {value: FakeWorker, configurable: true, writable: true});
  t.after(() => { if (original) Object.defineProperty(globalThis, 'Worker', original); else delete globalThis.Worker; });
  return workers;
}
const small = {calculation_ms: 2000, heap_bytes: 200 * 1024 * 1024};

test('defaults release after a width search but keep a short calculation loaded', () => {
  assert.ok(RELEASE_AFTER_MS >= 10000 && RELEASE_AFTER_MS <= 60000);
  assert.equal(RELEASE_HEAP_BYTES, 512 * 1024 * 1024);
});

test('a short calculation reuses the loaded engine', async t => {
  const workers = setup(t, [{status: 'complete', result: {z: 1}, ...small}, {status: 'complete', result: {z: 2}, ...small}]);
  const transport = new BrowserTransport();
  assert.equal(transport.engineLoaded, false);
  assert.deepEqual(await transport.run({action: 'analyze'}), {z: 1});
  assert.equal(transport.engineLoaded, true); assert.equal(transport.released, null);
  assert.deepEqual(await transport.run({action: 'analyze'}), {z: 2});
  assert.equal(workers.length, 1); assert.equal(workers[0].terminated, false);
});

test('a long calculation returns its exact result, then ends the Worker; the next run starts a new one', async t => {
  const result = {line: {z_diff: 100.00012345678901}, runtime: {wasm_heap_bytes: 300 * 1024 * 1024}};
  const workers = setup(t, [{status: 'complete', result, calculation_ms: 120000, heap_bytes: 300 * 1024 * 1024},
    {status: 'complete', result: {z: 3}, ...small}]);
  const transport = new BrowserTransport();
  assert.equal(await transport.run({action: 'design'}), result);
  assert.equal(workers[0].terminated, true);
  assert.equal(transport.engineLoaded, false);
  assert.deepEqual(transport.released, {reason: 'long calculation', heap_bytes: 300 * 1024 * 1024, calculation_ms: 120000});
  assert.deepEqual(await transport.run({action: 'analyze'}), {z: 3});
  assert.equal(workers.length, 2); assert.equal(workers[1].terminated, false);
  assert.equal(transport.released, null); assert.equal(transport.engineLoaded, true);
});

test('a large heap ends the Worker after a short run, including a non-fatal error', async t => {
  const workers = setup(t, [{status: 'error', message: 'not bracketed', history: [{stage: 'search'}], calculation_ms: 1000, heap_bytes: 600 * 1024 * 1024}]);
  const transport = new BrowserTransport();
  await assert.rejects(transport.run({action: 'design'}), error => error.message === 'not bracketed' && error.history.length === 1);
  assert.equal(workers[0].terminated, true);
  assert.equal(transport.released.reason, 'heap');
});

test('limits are configurable and missing measurements never release', async t => {
  const workers = setup(t, [{status: 'complete', result: {}}, {status: 'complete', result: {}, calculation_ms: 50, heap_bytes: 10}]);
  const transport = new BrowserTransport({releaseAfterMs: 100, releaseHeapBytes: 1});
  await transport.run({});
  assert.equal(workers[0].terminated, false);
  await transport.run({});
  assert.equal(workers[0].terminated, true); assert.equal(transport.released.reason, 'heap');
});

test('cancel still ends a running Worker and clears the release note', async t => {
  const workers = setup(t, []);
  const transport = new BrowserTransport();
  const run = transport.run({action: 'design'});
  const cancelled = assert.rejects(run, error => error.name === 'AbortError');
  await transport.cancel(); await cancelled;
  assert.equal(workers[0].terminated, true); assert.equal(transport.released, null); assert.equal(transport.engineLoaded, false);
});

test('a fatal load error is not treated as a loaded engine', async t => {
  const workers = setup(t, [{status: 'error', message: 'The browser calculation assets are not staged.', fatal: true}]);
  const transport = new BrowserTransport();
  await assert.rejects(transport.run({}), /not staged/);
  assert.equal(workers[0].terminated, true); assert.equal(transport.engineLoaded, false); assert.equal(transport.released, null);
});
