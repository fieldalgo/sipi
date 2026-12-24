// IBIS buffer data (sipi.ibis, experimental, read-only) in the eye module: open an .ibs file, see
// what the engine read, use a model's 20–80 % edge as the transmitter rise time, and save a
// package draft (sipi.network-assembly/1). The engine parses, measures and drafts
// (adapter ibis-open, ibis-tx, ibis-package); this file lays out its replies.

export const IBIS_MAX_BYTES = 8 * 1024 * 1024;
const p4 = v => (v === null || v === undefined) ? '—' : Number(v).toPrecision(4);
const ps = s => (s === null || s === undefined) ? '—' : `${Number((s * 1e12).toPrecision(4))} ps`;
const g = v => String(Number(Number(v).toPrecision(12)));

// One text line per model and corner: edges and output resistance, as the engine gave them.
export function modelSummary(name, model, corner) {
  const row = model.corners[corner] ?? {};
  const e = row.edges;
  const parts = [`${name} (${model.model_type ?? 'no Model_type'}), ${corner}:`];
  if (e) {
    parts.push(`ramp rise ${ps(e.ramp_rise_s)}, fall ${ps(e.ramp_fall_s)}`);
    for (const w of e.waveforms) parts.push(`${w.kind} waveform ${ps(w.t20_80_s)}`);
  } else if (row.edges_error) parts.push(row.edges_error);
  if (row.pulldown_ohm !== undefined) parts.push(`pulldown ${p4(row.pulldown_ohm)} Ω`);
  if (row.pullup_ohm !== undefined) parts.push(`pullup ${p4(row.pullup_ohm)} Ω`);
  return parts.join(' ');
}

// The rise-time field text for an engine edge time, and the exact seconds it stands for.
export function riseFromDraft(tx) {
  const seconds = tx.rise.t20_80_s;
  return {text: g(seconds * 1e12), seconds};
}

export function mountIbis(root, {transport, download, onEdge, frequencies}) {
  root.innerHTML = `<p class="hint">IBIS buffer data (experimental): the engine reads the non-AMI content of an .ibs file. Nothing is simulated from the buffer; the transmitter stays the eye's Gaussian edge, set here from the model's 20–80 % time, and the package draft must be reviewed before it is run.</p>
    <div class="files"><button type="button" class="ibis-open">Open .ibs…</button><input class="ibis-file" type="file" accept=".ibs,.IBS,text/plain" hidden></div>
    <div class="ibis-body" hidden>
      <p class="hint ibis-file-summary"></p>
      <div class="fields">
        <label>Model<select class="ibis-model"></select></label>
        <label>Corner<select class="ibis-corner"><option value="typ">typ</option><option value="min">min</option><option value="max">max</option></select></label>
        <label>Edge from<select class="ibis-source"><option value="ramp">[Ramp]</option><option value="waveform">Waveform table</option></select></label>
        <label>Edge<select class="ibis-edge"><option value="rise">Rise</option><option value="fall">Fall</option></select></label>
      </div>
      <p class="hint ibis-model-summary"></p>
      <div class="files"><button type="button" class="ibis-use">Use this edge as the rise time</button></div>
      <div class="fields">
        <label>Component<select class="ibis-component"></select></label>
        <label>Pin<select class="ibis-pin"></select></label>
      </div>
      <div class="files"><button type="button" class="ibis-package">Save package draft…</button></div>
      <ul class="hint ibis-review"></ul>
      <p class="hint ibis-unsupported"></p>
    </div>
    <p class="hint ibis-status" role="status" aria-live="polite"></p>`;
  const q = s => root.querySelector(s);
  const say = (text, error = false) => { q('.ibis-status').textContent = text; q('.ibis-status').classList.toggle('error', error); };
  let text = null, summary = null, fileName = '', busy = false;
  const option = (value, label = value) => Object.assign(document.createElement('option'), {value, textContent: label});
  function render() {
    q('.ibis-body').hidden = !summary;
    if (!summary) return;
    const model = summary.models[q('.ibis-model').value];
    q('.ibis-model-summary').textContent = model ? modelSummary(q('.ibis-model').value, model, q('.ibis-corner').value) : '';
    const part = summary.components[q('.ibis-component').value];
    const pin = q('.ibis-pin').value;
    q('.ibis-pin').replaceChildren(option('', 'Package values only'), ...(part?.pins ?? []).map(p => option(p.pin, `${p.pin} · ${p.signal} · ${p.model}`)));
    q('.ibis-pin').value = part?.pins.some(p => p.pin === pin) ? pin : '';
  }
  async function task(work) {
    if (busy) return;
    busy = true; for (const el of root.querySelectorAll('button, select')) el.disabled = true;
    try { await work(); } catch (error) { say(error.message, true); }
    finally { busy = false; for (const el of root.querySelectorAll('button, select')) el.disabled = false; }
  }
  q('.ibis-open').addEventListener('click', () => q('.ibis-file').click());
  q('.ibis-file').addEventListener('change', () => {
    const file = q('.ibis-file').files[0]; q('.ibis-file').value = ''; if (!file) return;
    task(async () => {
      if (file.size > IBIS_MAX_BYTES) throw new Error('IBIS files must be at most 8 MiB.');
      const content = await file.text();
      const reply = await transport.run({action: 'ibis-open', text: content});
      text = content; summary = reply; fileName = file.name;
      q('.ibis-model').replaceChildren(...Object.keys(reply.models).map(n => option(n)));
      q('.ibis-component').replaceChildren(...Object.keys(reply.components).map(n => option(n)));
      const names = Object.keys(reply.components).length, models = Object.keys(reply.models).length;
      q('.ibis-file-summary').textContent = `${file.name}: IBIS ${reply.version}, ${names} components, ${models} models.`;
      q('.ibis-unsupported').textContent = reply.unsupported.length
        ? `Not read: ${reply.unsupported.map(u => `${u.keyword} (line ${u.line}${u.count > 1 ? `, ${u.count}×` : ''})`).join(', ')}.` : '';
      q('.ibis-review').replaceChildren();
      render(); say(`Opened ${file.name}.`);
    });
  });
  for (const cls of ['.ibis-model', '.ibis-corner', '.ibis-component']) q(cls).addEventListener('change', render);
  q('.ibis-use').addEventListener('click', () => task(async () => {
    const reply = await transport.run({action: 'ibis-tx', text, model: q('.ibis-model').value, corner: q('.ibis-corner').value,
      source: q('.ibis-source').value, edge: q('.ibis-edge').value});
    const rise = riseFromDraft(reply.tx);
    onEdge(rise);
    q('.ibis-review').replaceChildren(...reply.review.map(line => Object.assign(document.createElement('li'), {textContent: line})));
    say(`Rise time set to ${rise.text} ps from ${fileName}.`);
  }));
  q('.ibis-package').addEventListener('click', () => task(async () => {
    const reply = await transport.run({action: 'ibis-package', text, component: q('.ibis-component').value,
      ...(q('.ibis-pin').value ? {pin: q('.ibis-pin').value} : {}), corner: q('.ibis-corner').value, frequency_hz: frequencies()});
    download('sipi-ibis-package.json', reply.document_text + '\n');
    q('.ibis-review').replaceChildren(...reply.review.map(line => Object.assign(document.createElement('li'), {textContent: line})));
    say('Saved sipi-ibis-package.json, a draft to review; open it in Saved analysis to run it.');
  }));
  return {setDisabled(on) { if (!busy) for (const el of root.querySelectorAll('button, select')) el.disabled = on; }};
}
