import test from 'node:test';
import assert from 'node:assert/strict';
import {linspace, lineDocument, touchstonePorts, portNames, defaultPortMap, joinLayout, assemblyDocument, MAX_LINE_FREQUENCIES} from '../ui/channel.js';

test('frequency grids end exactly at the stop value and are bounded', () => {
  const f = linspace(1e8, 2e10, 41);
  assert.equal(f.length, 41); assert.equal(f[0], 1e8); assert.equal(f.at(-1), 2e10);
  assert.throws(() => linspace(1e9, 1e8, 5), /increasing/);
  assert.throws(() => linspace(0, 1e9, MAX_LINE_FREQUENCIES + 1), /2 to/);
});

test('line documents carry the engine section and explicit conductor settings', () => {
  const doc = lineDocument({schema: 'sipi.cross-section/1'}, {frequency_hz: [1e9], length_m: 0.1, reference_ohms: 50, conductivity: 5.8e7, roughness: {kind: 'smooth'}, ground_thickness: 3.5e-5});
  assert.deepEqual(doc, {schema: 'sipi.transmission-line/8', cross_section: {schema: 'sipi.cross-section/1'}, frequency_hz: [1e9], materials: {}, length_m: 0.1, reference_ohms: 50,
    conductor: {kind: 'surface', conductivity: 5.8e7, ground_thickness: 3.5e-5, relative_permeability: 1, roughness: {kind: 'smooth'}}});
  assert.throws(() => lineDocument({}, {frequency_hz: [1], length_m: 0, reference_ohms: 50, conductivity: 1, roughness: {}, ground_thickness: 0}), /positive length/);
});

test('Touchstone port counts come from the name; names are explicit and unique', () => {
  assert.equal(touchstonePorts('coupon.S4P'), 4); assert.equal(touchstonePorts('a.s12p'), 12); assert.equal(touchstonePorts('a.txt'), null);
  assert.deepEqual(portNames(' a, b ,c,d', 4), ['a', 'b', 'c', 'd']);
  assert.throws(() => portNames('a,b', 4), /Enter 4 port names/);
  assert.throws(() => portNames('a,a', 2), /unique/);
});

test('the default port order pairs near and far ports of a two-signal line', () => {
  assert.deepEqual(defaultPortMap(['near:positive', 'near:negative', 'far:positive', 'far:negative']), ['near:positive', 'near:negative', 'far:positive', 'far:negative']);
  assert.deepEqual(defaultPortMap(['a', 'b', 'c', 'd']), ['a', 'b', 'c', 'd']);
  assert.equal(defaultPortMap(['a', 'b']), null);
});

test('joins list explicit unique outputs and refuse invalid pairings', () => {
  const current = ['near:p', 'near:n', 'far:p', 'far:n'], added = ['near:p', 'near:n', 'far:p', 'far:n'];
  assert.deepEqual(joinLayout(current, added, [['far:p', 'near:p'], ['far:n', 'near:n']], 'n2'), ['near:p', 'near:n', 'far:p', 'far:n']);
  assert.deepEqual(joinLayout(['a', 'b'], ['b', 'c'], [['a', 'c']], 'n2'), ['b', 'n2:b'], 'a colliding remaining name gets the network label');
  assert.throws(() => joinLayout(current, added, [], 'n2'), /at least one pair/);
  assert.throws(() => joinLayout(current, added, [['far:p', 'near:p'], ['far:p', 'near:n']], 'n2'), /only once/);
  assert.throws(() => joinLayout(current, added, [['x', 'near:p']], 'n2'), /current port/);
  assert.throws(() => joinLayout(['a'], ['b'], [['a', 'b']], 'n2'), /external port/);
});

test('assembly documents are version 2 with one join per added network', () => {
  const doc = assemblyDocument([{kind: 'touchstone'}, {kind: 'transmission-line'}], [{pairs: [['a', 'b']], names: ['x']}]);
  assert.deepEqual(doc, {schema: 'sipi.network-assembly/2', network: {kind: 'touchstone'}, connections: [{network: {kind: 'transmission-line'}, ports: [['a', 'b']], port_names: ['x']}]});
  assert.throws(() => assemblyDocument([{}], []), /at least two/);
});

test('engine requests of module 2 run one at a time, in order, and a failure does not block the next', async () => {
  const {serialTransport} = await import('../ui/channel.js');
  const log = []; let running = 0;
  const session = {run: async request => { running++; assert.equal(running, 1, 'no overlap'); log.push(request.n); await new Promise(r => setTimeout(r, 5)); running--; if (request.fail) throw new Error('refused'); return request.n; }};
  const engine = serialTransport(session);
  const results = await Promise.allSettled([engine.run({n: 1}), engine.run({n: 2, fail: true}), engine.run({n: 3})]);
  assert.deepEqual(log, [1, 2, 3]);
  assert.deepEqual(results.map(r => r.status), ['fulfilled', 'rejected', 'fulfilled']);
});
