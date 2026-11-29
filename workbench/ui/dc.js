// Low-frequency (DC) handling of the time-domain screens (eye, TDR). The choice follows
// the engine's own rules, asked of the adapter without any field solve (`dc-choice`):
// "given" when the data start at 0 Hz; "model" when every nested model has a 0 Hz
// response (sipi.model_dc.with_dc_sample accepts it); otherwise "extrapolate", with the
// engine's reason for refusing "model". The user can choose any value instead; a saved
// document keeps its own value.

export const DC_OPTIONS = [['auto', 'Automatic'], ['given', 'Given at 0 Hz'], ['model', 'Model at 0 Hz'], ['extrapolate', 'Extrapolate to 0 Hz']];
export const dcOptionsHtml = () => DC_OPTIONS.map(([v, t]) => `<option value="${v}">${t}</option>`).join('');

// The automatic choice for a network object (cached per object by the caller).
export async function chooseDc(transport, network) {
  return transport.run({action: 'dc-choice', network});
}
// The line beside the choice: what Automatic picked and why (the engine's refusal of
// "model" is kept in its own words, shown separately).
export function dcChoiceText(choice) {
  if (!choice) return '';
  if (choice.dc === 'given') return 'Automatic: given at 0 Hz — the data start at 0 Hz.';
  if (choice.dc === 'model') return 'Automatic: model at 0 Hz — every nested model has a 0 Hz response, so the engine evaluates it at 0 Hz.';
  return 'Automatic: extrapolate to 0 Hz — the data have no 0 Hz sample and the model has no 0 Hz response (reason below).';
}

// Engine notes about DC: their kind, for a guidance line in the interface language.
export function dcNoteKind(text) {
  if (/^DC extrapolation is unreliable/.test(text)) return 'dc-unreliable';
  if (/^DC extrapolated to/.test(text)) return 'dc-extrapolated';
  if (/^extrapolated DC .* exceeds .* clipped/.test(text)) return 'dc-clipped';
  if (/^data start at .* is extrapolated, not measured/.test(text)) return 'extrapolated-band';
  if (/^surface-impedance conductors have no DC response/.test(text)) return 'surface-dc';
  if (/^dc 'model': /.test(text)) return 'model-refused';
  if (/box_size: width\/height must lie in/.test(text)) return 'wide-line';
  return null;
}
export const DC_GUIDANCE = {
  'dc-extrapolated': 'Extrapolation: the engine fitted the first two samples; a 0 Hz sample or a model at 0 Hz removes this estimate.',
  'dc-unreliable': 'Unreliable extrapolation: the data start too high to resolve the response near 0 Hz. Add a 0 Hz sample or choose “Model at 0 Hz” when the model allows it.',
  'dc-clipped': 'Clipped value: the extrapolated value was out of range and was limited; the low-frequency part of the result is not reliable.',
  'extrapolated-band': 'Extrapolated band: below the first sample the response is not measured; band-pass data cannot stand for a baseband channel.',
  'surface-dc': 'Surface copper: surface-impedance copper has no DC value; for an exact DC use a volume line of the same cross-section, or data with a 0 Hz sample.',
  'model-refused': 'Unavailable model: a part of this network has no 0 Hz response; the engine names it.',
  'wide-line': 'Wide line: the fast loss path cannot be used for this width-to-height range; the engine’s message names the alternative (current method “volume-p1”).',
};

// The value a document builder writes for "auto" when it is called without the engine's
// choice: the data rule alone (0 Hz sample → given, else extrapolate).
export const dcFallback = frequencies => frequencies?.length && frequencies[0] === 0 ? 'given' : 'extrapolate';
