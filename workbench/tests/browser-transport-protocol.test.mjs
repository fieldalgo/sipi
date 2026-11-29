import test from 'node:test';
import assert from 'node:assert/strict';
import {BrowserTransport} from '../ui/browser-transport.js';

// A scripted stand-in for the Worker: each posted message is answered by `script`.
function install(t, script) {
  const workers = [];
  class FakeWorker {
    constructor() { this.posted = []; this.terminated = false; workers.push(this); }
    postMessage(message) { this.posted.push(message); queueMicrotask(() => script(message, reply => this.onmessage({data: reply}), this)); }
    terminate() { this.terminated = true; }
  }
  const original = Object.getOwnPropertyDescriptor(globalThis, 'Worker');
  Object.defineProperty(globalThis, 'Worker', {value: FakeWorker, configurable: true, writable: true});
  t.after(() => { if (original) Object.defineProperty(globalThis, 'Worker', original); else delete globalThis.Worker; });
  return workers;
}
const pin = 'a'.repeat(64);

test('run keeps the original message form unless progress is requested', async t => {
  const workers = install(t, (m, reply) => reply({id: m.id, status: 'complete', result: {echo: m.input}}));
  const transport = new BrowserTransport();
  assert.deepEqual(await transport.run({action: 'analyze'}), {echo: {action: 'analyze'}});
  assert.deepEqual(workers[0].posted, [{id: 1, input: {action: 'analyze'}}]);
});

test('progress messages reach the callback and do not settle the request', async t => {
  install(t, (m, reply) => {
    reply({id: m.id, type: 'progress', stage: 'verify', loaded: 1, total: 2});
    reply({id: m.id, type: 'progress', stage: 'calculating'});
    reply({id: m.id, status: 'complete', result: 7});
  });
  const seen = [];
  const transport = new BrowserTransport();
  assert.equal(await transport.run({action: 'analyze'}, {onProgress: p => seen.push(p.stage)}), 7);
  assert.deepEqual(seen, ['verify', 'calculating']);
});

test('the constructor progress callback applies to every request and asks the Worker for progress', async t => {
  const workers = install(t, (m, reply) => { reply({id: m.id, type: 'progress', stage: 'engine'}); reply({id: m.id, status: 'complete', result: m.id}); });
  const seen = [];
  const transport = new BrowserTransport({onProgress: p => seen.push([p.id, p.stage])});
  await transport.run({}); await transport.run({});
  assert.deepEqual(seen, [[1, 'engine'], [2, 'engine']]);
  assert.ok(workers[0].posted.every(m => m.progress === true));
});

test('info sends hello with the manifest pin and keeps the identity until reset', async t => {
  const identity = {sipi: '1.0', engine_commit: 'c'.repeat(40), manifest_sha256: pin};
  const workers = install(t, (m, reply) => reply({id: m.id, status: 'complete', result: identity}));
  const transport = new BrowserTransport({manifestSha256: pin});
  assert.deepEqual(await transport.info(), identity);
  assert.deepEqual(workers[0].posted[0], {id: 1, type: 'hello', manifest_sha256: pin});
  assert.deepEqual(transport.identity, identity);
  await transport.cancel();
  assert.equal(transport.identity, null);
  assert.ok(workers[0].terminated);
});

test('an invalid manifest pin is refused before a Worker starts', t => {
  const workers = install(t, () => assert.fail('no message expected'));
  assert.throws(() => new BrowserTransport({manifestSha256: 'ABC'}), /64 lowercase hex/);
  assert.equal(workers.length, 0);
});

test('a fatal error terminates the Worker and the next request starts a new one', async t => {
  let calls = 0;
  const workers = install(t, (m, reply) => reply(++calls === 1 ? {id: m.id, status: 'error', message: 'integrity', fatal: true} : {id: m.id, status: 'complete', result: 'ok'}));
  const transport = new BrowserTransport();
  await assert.rejects(transport.run({}), /integrity/);
  assert.ok(workers[0].terminated);
  assert.equal(await transport.run({}), 'ok');
  assert.equal(workers.length, 2);
});

test('cancel rejects the pending request with AbortError', async t => {
  install(t, () => {});
  const transport = new BrowserTransport();
  const pending = transport.run({});
  await transport.cancel();
  await assert.rejects(pending, error => error.name === 'AbortError');
});
