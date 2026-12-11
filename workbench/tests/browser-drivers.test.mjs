// The run list of workbench/tests/run-browser-drivers.mjs names every real-browser driver.
import {readdir, readFile} from 'node:fs/promises';
import {join} from 'node:path';
import test from 'node:test';
import assert from 'node:assert/strict';

const here = import.meta.dirname;
const manifest = JSON.parse(await readFile(join(here, 'browser-drivers.json'), 'utf8'));

test('every real-browser driver has at least one run', async () => {
  const drivers = (await readdir(here)).filter(name => name.endsWith('-browser.mjs') || name === 'browser.mjs').map(name => 'workbench/tests/' + name);
  const listed = new Set(manifest.runs.map(run => run.driver));
  assert.deepEqual(drivers.filter(driver => !listed.has(driver)), []);
  assert.deepEqual([...listed].filter(driver => !drivers.includes(driver)), [], 'listed drivers exist');
});

test('runs have unique ids, a time limit and known placeholders', () => {
  const ids = manifest.runs.map(run => run.id);
  assert.equal(new Set(ids).size, ids.length);
  const known = new Set(['staged', 'site', 'out', 'web_corrupt', ...Object.keys(manifest.generators)]);
  for (const run of manifest.runs) {
    assert.ok(Number.isInteger(run.timeout_s) && run.timeout_s > 0, run.id);
    for (const [, key] of JSON.stringify([run.args, run.env ?? {}]).matchAll(/\{(\w+)\}/g)) assert.ok(known.has(key), `${run.id}: {${key}}`);
  }
});

test('drivers start the static server without the reverse lookup, not http.server', async () => {
  for (const name of (await readdir(here)).filter(name => name.endsWith('.mjs') && name !== 'run-browser-drivers.mjs')) {
    const text = await readFile(join(here, name), 'utf8');
    assert.doesNotMatch(text, /'-m',\s*'http\.server'/, name);
  }
});

test('a failed /api/ request is written to stderr with Chrome\'s error', async t => {
  const {workerEvents} = await import('./cdp.mjs');
  const lines = []; t.mock.method(console, 'error', line => lines.push(line));
  const apiRequests = [], onEvent = workerEvents({errors: [], workerTargets: [], remoteRequests: [], apiRequests});
  onEvent({method: 'Network.requestWillBeSent', params: {requestId: '7', request: {url: 'http://127.0.0.1:9/api/job#token=x', method: 'POST'}}});
  onEvent({method: 'Network.requestWillBeSent', params: {requestId: '8', request: {url: 'http://127.0.0.1:9/app.js', method: 'GET'}}});
  onEvent({method: 'Network.loadingFailed', params: {requestId: '8', errorText: 'net::ERR_FAILED'}});
  onEvent({method: 'Network.loadingFailed', params: {requestId: '7', errorText: 'net::ERR_CONNECTION_RESET'}});
  assert.deepEqual(lines, ['Network.loadingFailed POST http://127.0.0.1:9/api/job: net::ERR_CONNECTION_RESET']);
  assert.equal(apiRequests.length, 1);
});
