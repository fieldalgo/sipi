import test from 'node:test';
import assert from 'node:assert/strict';
import {DC_OPTIONS, dcChoiceText, dcNoteKind, DC_GUIDANCE, dcFallback} from '../ui/dc.js';
import {defaultState as tdrDefault, tdrDocument, stateFromDocument as tdrState, noteKind} from '../ui/tdr.js';
import {defaultState as eyeDefault, warningKind} from '../ui/eye.js';
import {translate} from '../ui/i18n.js';

// Engine texts as written (sipi.eye_engine, sipi.model_dc, the default lossy line).
const ENGINE = {
  'dc-extrapolated': 'DC extrapolated to 0.0303 from the first samples at 1e+08 and 2e+08 Hz',
  'dc-unreliable': 'DC extrapolation is unreliable: samples 1-2 and 2-3 give DC values 0.133 apart (the data start too high to resolve the response near DC); provide a 0 Hz sample',
  'dc-clipped': 'extrapolated DC 1.4 exceeds 1 in magnitude; clipped to 1',
  'extrapolated-band': 'data start at 1e+08 Hz (0.2 of the symbol rate): [0, 1e+08] Hz is extrapolated, not measured; bandpass data cannot represent a baseband channel',
  'surface-dc': "surface-impedance conductors have no DC response (Rs ~ sqrt(f) -> 0, internal inductance ~ 1/sqrt(f)), so DC is extrapolated from the data; for an exact DC use a volume-line (dc 'model') or data with a 0 Hz sample (dc 'given')",
  'model-refused': "dc 'model': network: Touchstone data hold no model to evaluate at 0 Hz; give data with a 0 Hz sample (dc 'given') or use dc 'extrapolate'",
  'wide-line': "box_size: width/height must lie in [0.25, 4]; set current_method 'volume-p1' to use the P1 volume-mesh surface currents",
};

test('the choice offers Automatic and the three engine values', () => {
  assert.deepEqual(DC_OPTIONS.map(([v]) => v), ['auto', 'given', 'model', 'extrapolate']);
});

test('engine DC notes are recognised and get a guidance line in both languages', () => {
  for (const [kind, text] of Object.entries(ENGINE)) {
    assert.equal(dcNoteKind(text), kind, text);
    assert.match(DC_GUIDANCE[kind], /^[A-Z][a-z-]+( [a-z]+)?: /);
    const korean = translate(DC_GUIDANCE[kind]);
    assert.ok(korean && /[가-힣]/.test(korean), kind);
  }
  assert.equal(dcNoteKind('grid Nyquist 1.7e+11 Hz exceeds the data band'), null);
  // The TDR and eye screens use the same kinds.
  assert.equal(noteKind(ENGINE['dc-unreliable']), 'dc-unreliable');
  assert.equal(warningKind(ENGINE['extrapolated-band']), 'extrapolated-band');
});

test('the automatic choice is shown with its reason', () => {
  assert.match(dcChoiceText({dc: 'given'}), /^Automatic: given at 0 Hz/);
  assert.match(dcChoiceText({dc: 'model'}), /^Automatic: model at 0 Hz/);
  assert.match(dcChoiceText({dc: 'extrapolate', refused: ENGINE['model-refused']}), /^Automatic: extrapolate to 0 Hz .*reason below/);
  for (const dc of ['given', 'model', 'extrapolate']) assert.match(translate(dcChoiceText({dc})) ?? '', /^자동: /);
  assert.equal(dcChoiceText(null), '');
});

test('new forms start on Automatic; builders called without the engine use the data rule', () => {
  assert.equal(eyeDefault().time.dc, 'auto');
  const s = tdrDefault([0, 1e8, 2e8]);
  assert.equal(s.dc, 'auto'); assert.equal(s.dc_fallback, 'given');
  assert.equal(dcFallback([1e8]), 'extrapolate');
  const network = {kind: 'rlgc', frequency_hz: [0, 1e8, 2e8]};
  assert.equal(tdrDocument(network, {...s, port: 'near:s'}).time_domain.dc, 'given');
  assert.equal(tdrDocument(network, {...s, port: 'near:s', dc: 'model'}).time_domain.dc, 'model');
});

test('an opened document keeps its own dc value', () => {
  const doc = tdrDocument({kind: 'rlgc', frequency_hz: [1e8, 2e8]}, {...tdrDefault([1e8, 2e8]), port: 'near:s', dc: 'model'});
  assert.equal(tdrState(doc).dc, 'model');
});
