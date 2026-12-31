// COM estimate helpers (ui/com.js): the sipi.com-estimate/1 document of the form in SI
// units, port pairs, exact reopening, the result lines, the estimate notice and Korean.
//   node --test workbench/tests/com.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';

import {COM_SCHEMA, scaled, defaultComState, comNumbers, comDocument, stateFromComDocument, pairsOf, portsText, resultRows, NOTICE} from '../ui/com.js';
import {translate} from '../ui/i18n.js';

// sipi.com_document.default_parameters() and default_package(): the Clause 93 tables.
const PARAMETERS = {bit_rate_bps: 25781250000, samples_per_ui: 32, der0: 1e-05, amplitude_v: 0.4, snr_tx_db: 27, eta0_v2_per_hz: 5.2e-17, sigma_rj_ui: 0.01, a_dd_ui: 0.05,
  rx_filter_ratio: 0.75, ctle_fz_hz: null, ctle_fp1_hz: null, ctle_fp2_hz: null, ctle_dc_gains_db: [-12, -11, -10, -9, -8, -7, -6, -5, -4, -3, -2, -1, 0],
  tx_pre_values: [-0.18, -0.16, -0.14, -0.12, -0.1, -0.08, -0.06, -0.04, -0.02, 0],
  tx_post_values: [-0.38, -0.36, -0.34, -0.32, -0.3, -0.28, -0.26, -0.24, -0.22, -0.2, -0.18, -0.16, -0.14, -0.12, -0.1, -0.08, -0.06, -0.04, -0.02, 0],
  dfe_bmax: Array(14).fill(1), tx_main_min: 0.62, window_ui: 4096, pre_ui: 64, voltage_step_v: 1e-05, band_taper: 0, fext_amplitude_v: 0.4, next_amplitude_v: 0.6, icn_order: 4};
const PACKAGE = {c_d_f: [2.5e-13, 2.5e-13], c_p_f: [1.8e-13, 1.8e-13], r_d_ohms: [55, 55], length_mm: [12, 12], z_c_ohms: 78.2, gamma0_per_mm: 0, a1_per_mm_sqrt_ghz: 0.001734,
  a2_per_mm_ghz: 0.0001455, tau_ns_per_mm: 0.006141};
const NETWORK = {kind: 'touchstone', text: '! a\n# Hz S RI R 50\n', ports: 4, port_names: ['p1', 'p2', 'p3', 'p4']};
const network = async id => ({...NETWORK, text: NETWORK.text + id});

test('a new document holds the Clause 93 defaults in SI units', async () => {
  const s = defaultComState();
  s.thru = {source: 'thru', ports: 'p1, p2, p3, p4'};
  const doc = await comDocument(s, network);
  assert.equal(doc.schema, COM_SCHEMA);
  assert.deepEqual(Object.keys(doc).sort(), ['budgets', 'channel', 'package', 'parameters', 'schema']);
  assert.deepEqual(doc.parameters, PARAMETERS);
  assert.equal(doc.package, null);
  assert.deepEqual(doc.budgets, {max_seconds: 120});
  assert.deepEqual(doc.channel, {reference_ohms: 50, thru: {network: {...NETWORK, text: NETWORK.text + 'thru'}, pairs: {tx: ['p1', 'p2'], rx: ['p3', 'p4']}}, fext: [], next: []});
  s.package = true;
  assert.deepEqual(comNumbers(s).package, PACKAGE);
});

test('aggressors go to fext or next in table order; missing choices are named', async () => {
  const s = defaultComState();
  s.thru = {source: 'thru', ports: 'p1, p2, p3, p4'};
  s.aggressors = [{kind: 'next', name: 'N', source: 'n', ports: 'p3, p4, p1, p2'}, {kind: 'fext', name: 'A', source: 'a', ports: 'p1,p2,p3,p4'}, {kind: 'fext', name: 'C', source: 'c', ports: 'p1, p2, p3, p4'}];
  const doc = await comDocument(s, network);
  assert.deepEqual(doc.channel.fext.map(a => a.name), ['A', 'C']);
  assert.deepEqual(doc.channel.next.map(a => [a.name, a.pairs]), [['N', {tx: ['p3', 'p4'], rx: ['p1', 'p2']}]]);
  s.aggressors[0].source = '';
  await assert.rejects(comDocument(s, network), /^Error: Choose the network of aggressor N\.$/);
  s.thru.source = '';
  await assert.rejects(comDocument(s, network), /^Error: Choose the thru network in Loss & channel\.$/);
});

test('ports are four names TX+, TX−, RX+, RX−', () => {
  assert.deepEqual(pairsOf(' a , b,c,d ', 'thru'), {tx: ['a', 'b'], rx: ['c', 'd']});
  assert.equal(portsText({tx: ['a', 'b'], rx: ['c', 'd']}), 'a, b, c, d');
  assert.throws(() => pairsOf('a, b, c', 'thru'), /^Error: Name four ports for the thru: TX\+, TX−, RX\+, RX−\.$/);
});

test('display units shift the decimal exponent; bad numbers are named', () => {
  assert.equal(scaled(25.78125, 9), 25781250000); assert.equal(scaled(5.2e-8, -9), 5.2e-17); assert.equal(scaled(0.25, -12), 2.5e-13);
  const s = defaultComState();
  s.fields['com-rate'] = 'fast';
  assert.throws(() => comNumbers(s), /^Error: Enter a number for the COM bit rate\.$/);
  s.fields['com-rate'] = '25'; s.fields['com-spui'] = '8.5';
  assert.throws(() => comNumbers(s), /^Error: Enter a whole number for the COM samples per UI\.$/);
  s.fields['com-spui'] = '8'; s.fields['com-gains'] = '-3, x';
  assert.throws(() => comNumbers(s), /^Error: Enter numbers separated by commas for the COM CTLE DC gains\.$/);
});

test('an opened document keeps its own numbers and networks', async () => {
  const doc = {schema: COM_SCHEMA,
    channel: {reference_ohms: 42.5, thru: {network: {...NETWORK, text: 'T'}, pairs: {tx: ['p2', 'p1'], rx: ['p4', 'p3']}},
      fext: [{name: 'A', network: {...NETWORK, text: 'A'}, pairs: {tx: ['p1', 'p2'], rx: ['p3', 'p4']}}], next: []},
    parameters: {...PARAMETERS, eta0_v2_per_hz: 1.2345678901234567e-17, ctle_fz_hz: 6.1e9, dfe_bmax: [0.5, 0.25], tx_main_min: 0.1 + 0.2},
    package: {...PACKAGE, c_d_f: [2.6e-13, 1.1e-13], length_mm: [12, 30]}, budgets: {max_seconds: 300}};
  const nets = {thru: {network: doc.channel.thru.network}, a: {network: doc.channel.fext[0].network}};
  const s = stateFromComDocument(doc, {thru: 'thru', fext: ['a'], next: []});
  assert.equal(s.fields['com-eta0'], '1.23456789012e-8');
  assert.equal(s.package, true); assert.equal(s.thru.ports, 'p2, p1, p4, p3');
  assert.deepEqual(await comDocument(s, async id => nets[id].network), doc);
  s.package = false;
  assert.equal((await comDocument(s, async id => nets[id].network)).package, null);
});

// Every field away from its default (the probe of 2026-12-31): opening the document and building it
// from the untouched form gives back every value, never a default or another field's value.
test('a document with every field changed round-trips through the form', async () => {
  const net = text => ({kind: 'touchstone', text, ports: 4, port_names: ['p1', 'p2', 'p3', 'p4']});
  const swapped = {tx: ['p2', 'p1'], rx: ['p4', 'p3']}, straight = {tx: ['p1', 'p2'], rx: ['p3', 'p4']};
  const doc = {schema: COM_SCHEMA,
    channel: {reference_ohms: 42.5, thru: {network: net('T'), pairs: swapped},
      fext: [{name: 'fext C', network: net('C'), pairs: swapped}, {name: 'A far', network: net('A'), pairs: straight}],
      next: [{name: 'near A', network: net('N'), pairs: swapped}]},
    parameters: {bit_rate_bps: 26.5625e9, samples_per_ui: 16, der0: 3.3e-6, amplitude_v: 0.4123456789012345, snr_tx_db: 26.9,
      eta0_v2_per_hz: 1.2345678901234567e-17, sigma_rj_ui: 0.0123, a_dd_ui: 0.047, rx_filter_ratio: 0.73,
      ctle_fz_hz: 6.64e9, ctle_fp1_hz: 6.5e9, ctle_fp2_hz: null, ctle_dc_gains_db: [-9.5, -6.25, -3, -0, 0],
      tx_pre_values: [-0.15, -0.075, -0], tx_post_values: [-0.3, -0.1 - 0.2, 0], tx_main_min: 0.1 + 0.2,
      dfe_bmax: [0.7, 0.35, 0.2, 0.1, 0.05], window_ui: 1024, pre_ui: 40, voltage_step_v: 2.5e-5, band_taper: 0.15,
      fext_amplitude_v: 0.37, next_amplitude_v: 0.65, icn_order: 3},
    package: {c_d_f: [2.6e-13, 1.1e-13], c_p_f: [1.9e-13, 0], r_d_ohms: [54, 47.5], length_mm: [11, 31.5], z_c_ohms: 85,
      gamma0_per_mm: 1e-4, a1_per_mm_sqrt_ghz: 0.0017, a2_per_mm_ghz: 0.00015, tau_ns_per_mm: 0.0062},
    budgets: {max_seconds: 250.5}};
  const nets = {t: doc.channel.thru.network, c: doc.channel.fext[0].network, a: doc.channel.fext[1].network, n: doc.channel.next[0].network};
  const s = stateFromComDocument(doc, {thru: 't', fext: ['c', 'a'], next: ['n']});
  assert.deepStrictEqual(await comDocument(s, async id => nets[id]), doc);   // deepStrictEqual also tells -0 from 0
  const bare = {...doc, channel: {...doc.channel, fext: [], next: []}, package: null,
    parameters: {...doc.parameters, dfe_bmax: [], ctle_fp2_hz: 2.6e10, ctle_fz_hz: null}};
  assert.deepStrictEqual(await comDocument(stateFromComDocument(bare, {thru: 't', fext: [], next: []}), async id => nets[id]), bare);
});

test('result lines come from the engine record', () => {
  const r = {com_db: 4.1234, fom_db: null, signal_v: 0.0123, interference_v: 0.0077, ctle_dc_gain_db: -7, tx_ffe: {pre: -0.1, main: 0.7, post: -0.2},
    sample_offset_ui: 0.03125, dfe_weights: [0.5, -0.25], sigma_tx_v: 1e-4, sigma_isi_v: 2e-4, sigma_n_v: 3e-4, sigma_jitter_rj_v: 4e-4, sigma_jitter_dd_v: 5e-4,
    sigma_xt_v: 0, icn_v: 0, evaluated: 2015};
  const rows = Object.fromEntries(resultRows(r));
  assert.equal(rows['COM estimate'], '4.123 dB'); assert.equal(rows['Figure of merit (FOM)'], '∞');
  assert.equal(rows['Signal A_s'], '12.300 mV'); assert.equal(rows['Transmitter FFE c(−1), c(0), c(1)'], '-0.100, 0.700, -0.200');
  assert.equal(rows['Equalizer settings searched'], '2015');
});

test('the notice says estimate, the comparison and the limits, and gives no verdict', () => {
  for (const words of ['Estimate, not a compliance result.', 'one reference implementation (SiCoPR 1.3.2)', 'synthetic channels only',
    'COM agreed within 0.1 dB in 8 of 12 comparisons', 'all 4 misses were 0.5 m channels', 'On 5 higher-loss cases', 'so those are unchecked',
    'the chosen equalizer can differ from the one the reference chose', '802.3ck', 'ERL']) assert.ok(NOTICE.includes(words), words);
  assert.doesNotMatch(NOTICE, /\bpass|fail|compliant\b/i);
  const ko = translate(NOTICE);
  assert.ok(ko && ko.includes('추정치') && ko.includes('12건 중 8건') && ko.includes('0.5 m') && ko.includes('대조하지 못했습니다') && ko.includes('등화 설정은 기준과 다를 수'));
  assert.doesNotMatch(ko, /합격|불합격|준수/);
});

test('messages read in Korean', () => {
  assert.equal(translate('Enter a number for the COM bit rate.'), 'COM 비트 전송률에 숫자를 입력하세요.');
  assert.equal(translate('Name four ports for the aggressor A: TX+, TX−, RX+, RX−.'), '공격자 A의 포트 네 개를 TX+, TX−, RX+, RX− 순서로 적으세요.');
  assert.equal(translate('Remove aggressor 2'), '공격자 2 삭제');
  assert.equal(translate('Saved sipi-com-estimate.json. It is larger than 256 KiB: run it with “sipi run FILE --max-input-bytes 8388608 --output result.json”.'),
    'sipi-com-estimate.json을 저장했습니다. 256 KiB보다 크므로 “sipi run FILE --max-input-bytes 8388608 --output result.json”로 실행하세요.');
  assert.equal(translate('COM estimate'), 'COM 추정');
});
