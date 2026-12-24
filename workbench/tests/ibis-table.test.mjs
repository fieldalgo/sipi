// Pure helpers of the web IBIS panel (ibis.js) and the CSV table panel (tables.js). No engine:
// the engine's replies are checked in test_ibis_table_adapter.py and the browser drivers.
//   node --test workbench/tests/ibis-table.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {modelSummary, riseFromDraft} from '../ui/ibis.js';
import {resultFileName, LENGTH_UNITS, FREQUENCY_UNITS} from '../ui/tables.js';

test('the model summary shows the engine values with units', () => {
  const model = {model_type: 'Output', corners: {typ: {edges: {ramp_rise_s: 1.2e-10, ramp_fall_s: 1.1e-10, waveforms: [{kind: 'rising', t20_80_s: 3.465793087556246e-10}]},
    pulldown_ohm: 20.000000000000004}, min: {edges_error: 'rising waveform has no swing in the min column'}}};
  assert.equal(modelSummary('drv', model, 'typ'), 'drv (Output), typ: ramp rise 120 ps, fall 110 ps rising waveform 346.6 ps pulldown 20.00 Ω');
  assert.equal(modelSummary('drv', model, 'min'), 'drv (Output), min: rising waveform has no swing in the min column');
  assert.equal(modelSummary('x', {model_type: null, corners: {}}, 'max'), 'x (no Model_type), max:');
});

test('a rise time from IBIS keeps its exact seconds beside the shown text', () => {
  const rise = riseFromDraft({rise: {t20_80_s: 3.465793087556246e-10}});
  assert.equal(rise.text, '346.579308756');
  assert.equal(rise.seconds, 3.465793087556246e-10);
  assert.notEqual(Number(rise.text) * 1e-12, rise.seconds, 'the shown text alone would change the document');
});

test('result table file names and the CLI unit lists', () => {
  assert.equal(resultFileName(''), 'sipi-result.csv');
  assert.equal(resultFileName('propagation'), 'sipi-result-propagation.csv');
  assert.equal(resultFileName('a/b c'), 'sipi-result-a_b_c.csv');
  assert.deepEqual(LENGTH_UNITS, ['m', 'mm', 'um', 'mil', 'in']);
  assert.deepEqual(FREQUENCY_UNITS, ['Hz', 'kHz', 'MHz', 'GHz']);
});
