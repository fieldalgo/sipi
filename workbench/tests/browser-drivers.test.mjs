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
